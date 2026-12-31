import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import engine, get_db
from app.main import app
from app.models import Asset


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


def test_create_asset_with_label_and_notes(client, db_session):
    payload = {
        "label": "Servidor de aplicação",
        "notes": "Ativo utilizado para testes da API.",
    }

    response = client.post("/assets", json=payload)

    assert response.status_code == 201

    data = response.json()

    assert uuid.UUID(data["id"])
    assert data["label"] == payload["label"]
    assert data["notes"] == payload["notes"]
    assert data["created_at"] is not None
    assert data["updated_at"] is not None

    asset = db_session.get(Asset, uuid.UUID(data["id"]))

    assert asset is not None
    assert asset.label == payload["label"]
    assert asset.notes == payload["notes"]


def test_create_asset_without_optional_fields(client, db_session):
    response = client.post("/assets", json={})

    assert response.status_code == 201

    data = response.json()

    assert uuid.UUID(data["id"])
    assert data["label"] is None
    assert data["notes"] is None
    assert data["created_at"] is not None
    assert data["updated_at"] is not None

    asset = db_session.get(Asset, uuid.UUID(data["id"]))

    assert asset is not None
    assert asset.label is None
    assert asset.notes is None


def test_create_asset_rejects_label_exceeding_max_length(client):
    response = client.post(
        "/assets",
        json={"label": "A" * 256},
    )

    assert response.status_code == 422


def test_create_asset_rejects_notes_exceeding_max_length(client):
    response = client.post(
        "/assets",
        json={"notes": "A" * 2001},
    )

    assert response.status_code == 422
