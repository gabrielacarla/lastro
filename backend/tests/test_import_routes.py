import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import engine, get_db
from app.main import app
from app.models import (
    DataSource,
    DataSourceType,
    ScanExecution,
    ScanExecutionStatus,
)
from app.services.csv_import import MAX_FILE_SIZE


CSV_CONTENT = (
    "source_record_id,hostname,ip_address,mac_address,"
    "operating_system,observed_at\n"
    "record-1,server-01,192.168.1.10,00:11:22:33:44:55,"
    "Linux,2026-12-08T10:00:00Z"
).encode("utf-8")


@pytest.fixture
def db_session():
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
    )

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def inventory_source(db_session):
    source = DataSource(
        name=f"Inventário de teste {uuid.uuid4().hex[:8]}",
        source_type=DataSourceType.INVENTORY,
    )

    db_session.add(source)
    db_session.flush()

    return source


def test_creates_data_source(client):
    response = client.post(
        "/data-sources",
        json={
            "name": "Inventário principal",
            "source_type": "inventory",
            "description": "Fonte de teste",
        },
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Inventário principal"
    assert response.json()["source_type"] == "inventory"
    assert response.json()["description"] == "Fonte de teste"
    assert response.json()["is_active"] is True


def test_rejects_data_source_with_blank_name(client):
    response = client.post(
        "/data-sources",
        json={
            "name": "   ",
            "source_type": "inventory",
        },
    )

    assert response.status_code == 422


def test_imports_csv_through_api(client, inventory_source):
    response = client.post(
        f"/data-sources/{inventory_source.id}/imports",
        files={
            "file": (
                "inventario.csv",
                CSV_CONTENT,
                "text/csv",
            )
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["filename"] == "inventario.csv"
    assert data["status"] == "completed"
    assert data["total_records"] == 1
    assert data["processed_records"] == 1
    assert data["duplicate"] is False


def test_returns_existing_batch_when_csv_is_reimported(
    client,
    inventory_source,
):
    first_response = client.post(
        f"/data-sources/{inventory_source.id}/imports",
        files={
            "file": (
                "inventario.csv",
                CSV_CONTENT,
                "text/csv",
            )
        },
    )

    second_response = client.post(
        f"/data-sources/{inventory_source.id}/imports",
        files={
            "file": (
                "outro-nome.csv",
                CSV_CONTENT,
                "text/csv",
            )
        },
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 200
    assert second_response.json()["id"] == first_response.json()["id"]
    assert second_response.json()["duplicate"] is True


def test_returns_not_found_for_unknown_data_source(client):
    response = client.post(
        f"/data-sources/{uuid.uuid4()}/imports",
        files={
            "file": (
                "inventario.csv",
                CSV_CONTENT,
                "text/csv",
            )
        },
    )

    assert response.status_code == 404


def test_rejects_inactive_data_source(client, db_session):
    source = DataSource(
        name=f"Fonte inativa {uuid.uuid4().hex[:8]}",
        source_type=DataSourceType.INVENTORY,
        is_active=False,
    )

    db_session.add(source)
    db_session.flush()

    response = client.post(
        f"/data-sources/{source.id}/imports",
        files={
            "file": (
                "inventario.csv",
                CSV_CONTENT,
                "text/csv",
            )
        },
    )

    assert response.status_code == 409


def test_rejects_non_inventory_data_source(client, db_session):
    source = DataSource(
        name=f"Fonte CMDB {uuid.uuid4().hex[:8]}",
        source_type=DataSourceType.CMDB,
    )

    db_session.add(source)
    db_session.flush()

    response = client.post(
        f"/data-sources/{source.id}/imports",
        files={
            "file": (
                "inventario.csv",
                CSV_CONTENT,
                "text/csv",
            )
        },
    )

    assert response.status_code == 422


def test_rejects_scan_from_another_data_source(
    client,
    db_session,
    inventory_source,
):
    another_source = DataSource(
        name=f"Outra fonte {uuid.uuid4().hex[:8]}",
        source_type=DataSourceType.INVENTORY,
    )

    db_session.add(another_source)
    db_session.flush()

    scan = ScanExecution(
        data_source_id=another_source.id,
        started_at=datetime.now(timezone.utc),
        status=ScanExecutionStatus.COMPLETED,
        scope={"targets": ["192.168.2.0/24"]},
    )

    db_session.add(scan)
    db_session.flush()

    response = client.post(
        f"/data-sources/{inventory_source.id}/imports",
        data={"scan_execution_id": str(scan.id)},
        files={
            "file": (
                "inventario.csv",
                CSV_CONTENT,
                "text/csv",
            )
        },
    )

    assert response.status_code == 422
    assert "não pertence a esta fonte" in response.json()["detail"]


def test_rejects_file_with_wrong_extension(
    client,
    inventory_source,
):
    response = client.post(
        f"/data-sources/{inventory_source.id}/imports",
        files={
            "file": (
                "inventario.txt",
                CSV_CONTENT,
                "text/plain",
            )
        },
    )

    assert response.status_code == 422
    assert "extensão .csv" in response.json()["detail"]


def test_rejects_file_larger_than_limit(
    client,
    inventory_source,
):
    response = client.post(
        f"/data-sources/{inventory_source.id}/imports",
        files={
            "file": (
                "inventario.csv",
                b"x" * (MAX_FILE_SIZE + 1),
                "text/csv",
            )
        },
    )

    assert response.status_code == 413


def test_returns_validation_error_for_invalid_csv(
    client,
    inventory_source,
):
    response = client.post(
        f"/data-sources/{inventory_source.id}/imports",
        files={
            "file": (
                "inventario.csv",
                b"hostname,ip_address\nserver-01,192.168.1.10",
                "text/csv",
            )
        },
    )

    assert response.status_code == 422
    assert "Colunas ausentes" in response.json()["detail"]