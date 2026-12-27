import uuid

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
    ReconciliationAssessment,
    ReconciliationClassification,
    ReconciliationDecision,
    ReconciliationDecisionStatus,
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


@pytest.fixture
def reconciliation_records(db_session):
    data_source = DataSource(
        name=f"Fonte de teste {uuid.uuid4().hex[:8]}",
        source_type=DataSourceType.INVENTORY,
    )
    asset = Asset(label="Servidor principal")
    observation = AssetObservation(
        data_source=data_source,
        hostname="server-01",
        raw_data={"hostname": "server-01"},
    )

    db_session.add_all([data_source, asset, observation])
    db_session.flush()

    return asset, observation


@pytest.fixture
def assessment(db_session, reconciliation_records):
    asset, observation = reconciliation_records

    record = ReconciliationAssessment(
        observation=observation,
        candidate_asset=asset,
        classification=ReconciliationClassification.CONFIRMED,
        reasons={
            "matching_attributes": [
                {
                    "attribute": "hostname",
                    "description": "Hostname correspondente.",
                }
            ],
            "divergent_attributes": [],
            "unavailable_attributes": [],
        },
    )

    db_session.add(record)
    db_session.flush()

    return record


def test_creates_pending_decision_without_justification(
    client,
    reconciliation_records,
):
    asset, observation = reconciliation_records

    response = client.post(
        "/reconciliation/decisions",
        json={
            "observation_id": str(observation.id),
            "asset_id": str(asset.id),
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["observation_id"] == str(observation.id)
    assert data["asset_id"] == str(asset.id)
    assert data["status"] == "pending"
    assert data["justification"] is None
    assert data["decided_at"] is None
    assert data["superseded_by_id"] is None


def test_creates_pending_decision_with_justification(
    client,
    reconciliation_records,
):
    asset, observation = reconciliation_records

    response = client.post(
        "/reconciliation/decisions",
        json={
            "observation_id": str(observation.id),
            "asset_id": str(asset.id),
            "justification": "Associação aguardando revisão.",
        },
    )

    assert response.status_code == 201
    assert response.json()["justification"] == (
        "Associação aguardando revisão."
    )


def test_returns_not_found_for_unknown_observation_when_creating_decision(
    client,
):
    response = client.post(
        "/reconciliation/decisions",
        json={
            "observation_id": str(uuid.uuid4()),
            "asset_id": str(uuid.uuid4()),
        },
    )

    assert response.status_code == 404


def test_returns_not_found_for_unknown_asset_when_creating_decision(
    client,
    reconciliation_records,
):
    _, observation = reconciliation_records

    response = client.post(
        "/reconciliation/decisions",
        json={
            "observation_id": str(observation.id),
            "asset_id": str(uuid.uuid4()),
        },
    )

    assert response.status_code == 404


def test_returns_assessments_for_observation(
    client,
    reconciliation_records,
    assessment,
):
    _, observation = reconciliation_records

    response = client.get(
        f"/reconciliation/observations/{observation.id}/assessments"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["id"] == str(assessment.id)
    assert data[0]["classification"] == "confirmed"
    assert data[0]["reasons"]["matching_attributes"][0]["attribute"] == (
        "hostname"
    )


def test_returns_decisions_for_observation(
    client,
    db_session,
    reconciliation_records,
):
    asset, observation = reconciliation_records

    decision = ReconciliationDecision(
        observation=observation,
        asset=asset,
        status=ReconciliationDecisionStatus.PENDING,
    )

    db_session.add(decision)
    db_session.flush()

    response = client.get(
        f"/reconciliation/observations/{observation.id}/decisions"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["id"] == str(decision.id)
    assert data[0]["status"] == "pending"
    assert data[0]["superseded_by_id"] is None


def test_returns_not_found_for_unknown_observation_assessments(client):
    response = client.get(
        f"/reconciliation/observations/{uuid.uuid4()}/assessments"
    )

    assert response.status_code == 404


def test_returns_not_found_for_unknown_observation_decisions(client):
    response = client.get(
        f"/reconciliation/observations/{uuid.uuid4()}/decisions"
    )

    assert response.status_code == 404

@pytest.mark.parametrize("decision_status", ["confirmed", "rejected"])
def test_finalizes_pending_decision_with_justification(
    client,
    reconciliation_records,
    decision_status,
):
    asset, observation = reconciliation_records

    creation_response = client.post(
        "/reconciliation/decisions",
        json={
            "observation_id": str(observation.id),
            "asset_id": str(asset.id),
        },
    )

    assert creation_response.status_code == 201

    decision_id = creation_response.json()["id"]

    response = client.patch(
        f"/reconciliation/decisions/{decision_id}",
        json={
            "status": decision_status,
            "justification": "Identificadores analisados manualmente.",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == decision_id
    assert data["status"] == decision_status
    assert data["justification"] == (
        "Identificadores analisados manualmente."
    )
    assert data["decided_at"] is not None


@pytest.mark.parametrize("decision_status", ["confirmed", "rejected"])
@pytest.mark.parametrize("justification", [None, "   "])
def test_rejects_finalization_without_valid_justification(
    client,
    reconciliation_records,
    decision_status,
    justification,
):
    asset, observation = reconciliation_records

    creation_response = client.post(
        "/reconciliation/decisions",
        json={
            "observation_id": str(observation.id),
            "asset_id": str(asset.id),
        },
    )

    assert creation_response.status_code == 201

    decision_id = creation_response.json()["id"]

    response = client.patch(
        f"/reconciliation/decisions/{decision_id}",
        json={
            "status": decision_status,
            "justification": justification,
        },
    )

    assert response.status_code == 422

    decisions_response = client.get(
        f"/reconciliation/observations/{observation.id}/decisions"
    )

    assert decisions_response.status_code == 200
    assert decisions_response.json()[0]["status"] == "pending"

def test_supersedes_active_confirmation_and_preserves_history(
    client,
    reconciliation_records,
):
    asset, observation = reconciliation_records

    first_creation = client.post(
        "/reconciliation/decisions",
        json={
            "observation_id": str(observation.id),
            "asset_id": str(asset.id),
        },
    )
    assert first_creation.status_code == 201

    previous_id = first_creation.json()["id"]

    first_confirmation = client.patch(
        f"/reconciliation/decisions/{previous_id}",
        json={
            "status": "confirmed",
            "justification": "Primeira associação confirmada.",
        },
    )
    assert first_confirmation.status_code == 200

    second_creation = client.post(
        "/reconciliation/decisions",
        json={
            "observation_id": str(observation.id),
            "asset_id": str(asset.id),
        },
    )
    assert second_creation.status_code == 201

    new_id = second_creation.json()["id"]

    replacement = client.patch(
        f"/reconciliation/decisions/{new_id}",
        json={
            "status": "confirmed",
            "justification": "Associação revisada e corrigida.",
            "supersedes_decision_id": previous_id,
        },
    )

    assert replacement.status_code == 200
    assert replacement.json()["status"] == "confirmed"

    history = client.get(
        f"/reconciliation/observations/{observation.id}/decisions"
    )

    assert history.status_code == 200

    decisions = {
        decision["id"]: decision
        for decision in history.json()
    }

    assert len(decisions) == 2
    assert decisions[previous_id]["status"] == "confirmed"
    assert decisions[previous_id]["superseded_by_id"] == new_id
    assert decisions[new_id]["status"] == "confirmed"
    assert decisions[new_id]["superseded_by_id"] is None


def test_rejects_second_active_confirmation(
    client,
    reconciliation_records,
):
    asset, observation = reconciliation_records

    first_creation = client.post(
        "/reconciliation/decisions",
        json={
            "observation_id": str(observation.id),
            "asset_id": str(asset.id),
        },
    )
    assert first_creation.status_code == 201

    first_id = first_creation.json()["id"]

    confirmation = client.patch(
        f"/reconciliation/decisions/{first_id}",
        json={
            "status": "confirmed",
            "justification": "Associação confirmada.",
        },
    )
    assert confirmation.status_code == 200

    second_creation = client.post(
        "/reconciliation/decisions",
        json={
            "observation_id": str(observation.id),
            "asset_id": str(asset.id),
        },
    )
    assert second_creation.status_code == 201

    second_id = second_creation.json()["id"]

    response = client.patch(
        f"/reconciliation/decisions/{second_id}",
        json={
            "status": "confirmed",
            "justification": "Nova confirmação sem substituição.",
        },
    )

    assert response.status_code == 409


def test_rejects_supersession_of_unknown_decision(
    client,
    reconciliation_records,
):
    asset, observation = reconciliation_records

    creation = client.post(
        "/reconciliation/decisions",
        json={
            "observation_id": str(observation.id),
            "asset_id": str(asset.id),
        },
    )
    assert creation.status_code == 201

    decision_id = creation.json()["id"]

    response = client.patch(
        f"/reconciliation/decisions/{decision_id}",
        json={
            "status": "confirmed",
            "justification": "Tentativa de substituição.",
            "supersedes_decision_id": str(uuid.uuid4()),
        },
    )

    assert response.status_code == 409


def test_rejects_supersession_when_rejecting_decision(
    client,
    reconciliation_records,
):
    asset, observation = reconciliation_records

    previous_creation = client.post(
        "/reconciliation/decisions",
        json={
            "observation_id": str(observation.id),
            "asset_id": str(asset.id),
        },
    )
    assert previous_creation.status_code == 201

    previous_id = previous_creation.json()["id"]

    confirmation = client.patch(
        f"/reconciliation/decisions/{previous_id}",
        json={
            "status": "confirmed",
            "justification": "Associação confirmada.",
        },
    )
    assert confirmation.status_code == 200

    new_creation = client.post(
        "/reconciliation/decisions",
        json={
            "observation_id": str(observation.id),
            "asset_id": str(asset.id),
        },
    )
    assert new_creation.status_code == 201

    new_id = new_creation.json()["id"]

    response = client.patch(
        f"/reconciliation/decisions/{new_id}",
        json={
            "status": "rejected",
            "justification": "Associação não corresponde.",
            "supersedes_decision_id": previous_id,
        },
    )

    assert response.status_code == 409


@pytest.mark.parametrize("decision_status", ["confirmed", "rejected"])
def test_prevents_finalizing_decision_twice(
    client,
    reconciliation_records,
    decision_status,
):
    asset, observation = reconciliation_records

    creation = client.post(
        "/reconciliation/decisions",
        json={
            "observation_id": str(observation.id),
            "asset_id": str(asset.id),
        },
    )
    assert creation.status_code == 201

    decision_id = creation.json()["id"]

    first_update = client.patch(
        f"/reconciliation/decisions/{decision_id}",
        json={
            "status": decision_status,
            "justification": "Decisão registrada.",
        },
    )
    assert first_update.status_code == 200

    second_update = client.patch(
        f"/reconciliation/decisions/{decision_id}",
        json={
            "status": "confirmed",
            "justification": "Tentativa de alteração posterior.",
        },
    )

    assert second_update.status_code == 409


def test_rejects_supersession_from_another_observation(
    client,
    db_session,
    reconciliation_records,
):
    asset, observation = reconciliation_records

    previous_creation = client.post(
        "/reconciliation/decisions",
        json={
            "observation_id": str(observation.id),
            "asset_id": str(asset.id),
        },
    )
    assert previous_creation.status_code == 201

    previous_id = previous_creation.json()["id"]

    confirmation = client.patch(
        f"/reconciliation/decisions/{previous_id}",
        json={
            "status": "confirmed",
            "justification": "Associação confirmada.",
        },
    )
    assert confirmation.status_code == 200

    other_observation = AssetObservation(
        data_source=observation.data_source,
        hostname="server-02",
        raw_data={"hostname": "server-02"},
    )
    db_session.add(other_observation)
    db_session.flush()

    new_creation = client.post(
        "/reconciliation/decisions",
        json={
            "observation_id": str(other_observation.id),
            "asset_id": str(asset.id),
        },
    )
    assert new_creation.status_code == 201

    new_id = new_creation.json()["id"]

    response = client.patch(
        f"/reconciliation/decisions/{new_id}",
        json={
            "status": "confirmed",
            "justification": "Tentativa de substituir outra observação.",
            "supersedes_decision_id": previous_id,
        },
    )

    assert response.status_code == 409

    history = client.get(
        f"/reconciliation/observations/{observation.id}/decisions"
    )
    assert history.status_code == 200
    assert history.json()[0]["superseded_by_id"] is None


def test_rejects_supersession_of_already_superseded_decision(
    client,
    reconciliation_records,
):
    asset, observation = reconciliation_records

    first_creation = client.post(
        "/reconciliation/decisions",
        json={
            "observation_id": str(observation.id),
            "asset_id": str(asset.id),
        },
    )
    assert first_creation.status_code == 201

    first_id = first_creation.json()["id"]

    first_confirmation = client.patch(
        f"/reconciliation/decisions/{first_id}",
        json={
            "status": "confirmed",
            "justification": "Primeira confirmação.",
        },
    )
    assert first_confirmation.status_code == 200

    second_creation = client.post(
        "/reconciliation/decisions",
        json={
            "observation_id": str(observation.id),
            "asset_id": str(asset.id),
        },
    )
    assert second_creation.status_code == 201

    second_id = second_creation.json()["id"]

    second_confirmation = client.patch(
        f"/reconciliation/decisions/{second_id}",
        json={
            "status": "confirmed",
            "justification": "Segunda confirmação.",
            "supersedes_decision_id": first_id,
        },
    )
    assert second_confirmation.status_code == 200

    third_creation = client.post(
        "/reconciliation/decisions",
        json={
            "observation_id": str(observation.id),
            "asset_id": str(asset.id),
        },
    )
    assert third_creation.status_code == 201

    third_id = third_creation.json()["id"]

    response = client.patch(
        f"/reconciliation/decisions/{third_id}",
        json={
            "status": "confirmed",
            "justification": "Tentativa de reutilizar confirmação antiga.",
            "supersedes_decision_id": first_id,
        },
    )

    assert response.status_code == 409