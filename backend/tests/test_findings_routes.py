import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import engine, get_db
from app.main import app
from app.models import (
    Asset,
    AssetObservation,
    DataSource,
    DataSourceType,
    Finding,
    FindingStatus,
    FindingStatusHistory,
    FindingType,
    ReconciliationAssessment,
    ReconciliationClassification,
)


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


def create_finding(
    db_session,
    *,
    status=FindingStatus.OPEN,
    identity_key=None,
    last_detected_at=None,
):
    now = datetime.now(timezone.utc)

    finding = Finding(
        finding_type=FindingType.ASSET_IDENTITY_CONFLICT,
        identity_key=identity_key or uuid.uuid4().hex.ljust(64, "a"),
        title="Conflito de identidade | hostname",
        description="Valor observado: host-a | Valor de referência: host-b",
        status=status,
        first_detected_at=now,
        last_detected_at=last_detected_at or now,
        resolved_at=now if status == FindingStatus.RESOLVED else None,
        dismissed_at=now if status == FindingStatus.DISMISSED else None,
    )

    db_session.add(finding)
    db_session.flush()

    return finding


@pytest.fixture
def detailed_records(db_session):
    source = DataSource(
        name=f"Fonte de teste {uuid.uuid4().hex[:8]}",
        source_type=DataSourceType.INVENTORY,
    )

    origin_observation = AssetObservation(
        data_source=source,
        source_record_id="origin-001",
        hostname="host-observed",
        raw_data={"hostname": "host-observed", "internal": "must-not-appear"},
    )

    candidate_observation = AssetObservation(
        data_source=source,
        source_record_id="candidate-001",
        hostname="host-reference",
        raw_data={"hostname": "host-reference", "internal": "must-not-appear"},
    )

    asset = Asset(label="Servidor principal")

    db_session.add_all([
        source,
        origin_observation,
        candidate_observation,
        asset,
    ])
    db_session.flush()

    assessment = ReconciliationAssessment(
        observation=origin_observation,
        candidate_observation=candidate_observation,
        candidate_asset=asset,
        classification=ReconciliationClassification.CONFLICTING,
        reasons={
            "divergent_attributes": [
                {"attribute": "hostname"},
            ],
        },
    )

    db_session.add(assessment)
    finding = create_finding(db_session)
    finding.observations.append(origin_observation)
    finding.assessments.append(assessment)

    db_session.flush()

    initial_history = FindingStatusHistory(
        finding_id=finding.id,
        previous_status=None,
        new_status=FindingStatus.OPEN,
        changed_at=finding.created_at,
        reason=None,
    )

    db_session.add(initial_history)
    db_session.flush()

    return {
        "finding": finding,
        "source": source,
        "origin_observation": origin_observation,
        "candidate_observation": candidate_observation,
        "asset": asset,
        "assessment": assessment,
    }


def test_lists_findings_with_pagination(client, db_session):
    first = create_finding(db_session)
    second = create_finding(db_session)
    third = create_finding(db_session)

    response = client.get(
        "/findings",
        params={"limit": 2, "offset": 0},
    )

    assert response.status_code == 200, response.text

    data = response.json()

    assert data["total"] == 3
    assert data["limit"] == 2
    assert data["offset"] == 0
    assert len(data["items"]) == 2

    timestamps = [
        item["last_detected_at"]
        for item in data["items"]
    ]

    assert timestamps == sorted(timestamps, reverse=True)


def test_lists_findings_with_status_and_type_filters(
    client,
    db_session,
):
    open_finding = create_finding(db_session)
    create_finding(db_session, status=FindingStatus.RESOLVED)

    response = client.get(
        "/findings",
        params={
            "status": "open",
            "finding_type": "asset_identity_conflict",
        },
    )

    assert response.status_code == 200, response.text

    data = response.json()

    assert data["total"] == 1
    assert data["items"][0]["id"] == str(open_finding.id)
    assert data["items"][0]["status"] == "open"


def test_lists_findings_with_date_filters(client, db_session):
    first_date = datetime(2026, 1, 10, tzinfo=timezone.utc)
    second_date = datetime(2026, 2, 10, tzinfo=timezone.utc)

    first = create_finding(
        db_session,
        last_detected_at=first_date,
    )
    create_finding(
        db_session,
        last_detected_at=second_date,
    )

    response = client.get(
        "/findings",
        params={
            "start_date": "2026-01-01T00:00:00Z",
            "end_date": "2026-01-31T23:59:59Z",
        },
    )

    assert response.status_code == 200, response.text

    data = response.json()

    assert data["total"] == 1
    assert data["items"][0]["id"] == str(first.id)


def test_returns_empty_list_when_no_findings_match(client):
    response = client.get(
        "/findings",
        params={"status": "dismissed"},
    )

    assert response.status_code == 200, response.text
    assert response.json()["items"] == []
    assert response.json()["total"] == 0


def test_rejects_invalid_date_range(client):
    response = client.get(
        "/findings",
        params={
            "start_date": "2026-02-01T00:00:00Z",
            "end_date": "2026-01-01T00:00:00Z",
        },
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": 101},
        {"offset": -1},
    ],
)
def test_rejects_invalid_pagination_parameters(client, params):
    response = client.get("/findings", params=params)

    assert response.status_code == 422


def test_returns_complete_finding_detail(client, detailed_records):
    finding = detailed_records["finding"]

    response = client.get(f"/findings/{finding.id}")

    assert response.status_code == 200, response.text

    data = response.json()

    assert data["id"] == str(finding.id)
    assert data["finding_type"] == "asset_identity_conflict"
    assert data["identity_key"] == finding.identity_key

    assert len(data["observations"]) == 1
    assert data["observations"][0]["hostname"] == "host-observed"
    assert data["observations"][0]["data_source"]["name"] == (
        detailed_records["source"].name
    )

    assert len(data["assessments"]) == 1

    assessment = data["assessments"][0]

    assert assessment["classification"] == "conflicting"
    assert assessment["candidate_asset"]["id"] == str(
        detailed_records["asset"].id
    )
    assert assessment["candidate_asset"]["label"] == "Servidor principal"

    assert assessment["observation"]["hostname"] == "host-observed"
    assert assessment["candidate_observation"]["hostname"] == "host-reference"

    assert len(data["status_history"]) == 1
    assert data["status_history"][0]["previous_status"] is None
    assert data["status_history"][0]["new_status"] == "open"


def test_does_not_expose_raw_data_in_finding_detail(
    client,
    detailed_records,
):
    finding = detailed_records["finding"]

    response = client.get(f"/findings/{finding.id}")

    assert response.status_code == 200, response.text

    data = response.json()

    assert "raw_data" not in data["observations"][0]
    assert "raw_data" not in data["assessments"][0]["observation"]
    assert "raw_data" not in data["assessments"][0]["candidate_observation"]


def test_returns_not_found_for_nonexistent_finding(client):
    response = client.get(f"/findings/{uuid.uuid4()}")

    assert response.status_code == 404


def test_returns_recurrence_relationships(client, db_session):
    predecessor = create_finding(
        db_session,
        status=FindingStatus.RESOLVED,
    )

    recurrence = Finding(
        finding_type=FindingType.ASSET_IDENTITY_CONFLICT,
        identity_key=predecessor.identity_key,
        title="Conflito de identidade | hostname",
        description="Nova ocorrência do conflito.",
        recurrence_of_id=predecessor.id,
    )

    db_session.add(recurrence)
    db_session.flush()

    predecessor_response = client.get(
        f"/findings/{predecessor.id}"
    )

    recurrence_response = client.get(
        f"/findings/{recurrence.id}"
    )

    assert predecessor_response.status_code == 200
    assert recurrence_response.status_code == 200

    predecessor_data = predecessor_response.json()
    recurrence_data = recurrence_response.json()

    assert len(predecessor_data["recurrences"]) == 1
    assert predecessor_data["recurrences"][0]["id"] == str(recurrence.id)

    assert recurrence_data["recurrence_of"]["id"] == str(predecessor.id)
    assert recurrence_data["recurrence_of_id"] == str(predecessor.id)


@pytest.mark.parametrize(
    ("new_status", "timestamp_field"),
    [
        ("resolved", "resolved_at"),
        ("dismissed", "dismissed_at"),
    ],
)
def test_closes_finding_and_records_status_history(
    client,
    db_session,
    new_status,
    timestamp_field,
):
    finding = create_finding(db_session)

    response = client.patch(
        f"/findings/{finding.id}/status",
        json={
            "status": new_status,
            "reason": "  Divergência analisada e encerrada.  ",
        },
    )

    assert response.status_code == 200, response.text

    data = response.json()

    assert data["id"] == str(finding.id)
    assert data["status"] == new_status
    assert data[timestamp_field] is not None

    db_session.refresh(finding)

    assert finding.status.value == new_status
    assert getattr(finding, timestamp_field) is not None


@pytest.mark.parametrize(
    "reason",
    [
        None,
        "",
        "   ",
    ],
)
def test_rejects_missing_or_blank_status_reason(
    client,
    db_session,
    reason,
):
    finding = create_finding(db_session)

    db_session.commit()

    payload = {"status": "resolved"}

    if reason is not None:
        payload["reason"] = reason

    response = client.patch(
        f"/findings/{finding.id}/status",
        json=payload,
    )

    assert response.status_code == 422

    finding_after_request = db_session.get(Finding, finding.id)

    assert finding_after_request is not None
    assert finding_after_request.status == FindingStatus.OPEN
    assert finding_after_request.resolved_at is None


def test_rejects_status_reason_longer_than_limit(
    client,
    db_session,
):
    finding = create_finding(db_session)
    db_session.commit()

    response = client.patch(
        f"/findings/{finding.id}/status",
        json={
            "status": "resolved",
            "reason": "x" * 2001,
        },
    )

    assert response.status_code == 422

    finding_after_request = db_session.get(Finding, finding.id)

    assert finding_after_request is not None
    assert finding_after_request.status == FindingStatus.OPEN


def test_rejects_invalid_status_transition(client, db_session):
    finding = create_finding(db_session)
    db_session.commit()

    response = client.patch(
        f"/findings/{finding.id}/status",
        json={
            "status": "open",
            "reason": "Tentativa de reabertura.",
        },
    )

    assert response.status_code == 422

    finding_after_request = db_session.get(Finding, finding.id)

    assert finding_after_request is not None
    assert finding_after_request.status == FindingStatus.OPEN


def test_rejects_transition_from_closed_finding(client, db_session):
    finding = create_finding(
        db_session,
        status=FindingStatus.RESOLVED,
    )

    response = client.patch(
        f"/findings/{finding.id}/status",
        json={
            "status": "dismissed",
            "reason": "Tentativa de alterar encerramento.",
        },
    )

    assert response.status_code == 409


def test_returns_not_found_when_closing_nonexistent_finding(client):
    response = client.patch(
        f"/findings/{uuid.uuid4()}/status",
        json={
            "status": "resolved",
            "reason": "Análise concluída.",
        },
    )

    assert response.status_code == 404