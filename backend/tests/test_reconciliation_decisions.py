import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import engine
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
def reconciliation_records(db_session):
    data_source = DataSource(
        name=f"Fonte de teste {uuid.uuid4().hex[:8]}",
        source_type=DataSourceType.INVENTORY,
    )
    asset = Asset()
    observation = AssetObservation(
        data_source=data_source,
        raw_data={},
    )

    db_session.add_all([data_source, asset, observation])
    db_session.flush()

    return asset, observation


def make_reasons():
    return {
        "matching_attributes": [
            {
                "attribute": "hostname",
                "description": "Hostname correspondente entre as observações.",
            },
            {
                "attribute": "mac_address",
                "description": "Endereço MAC correspondente entre as observações.",
            },
        ],
        "divergent_attributes": [
            {
                "attribute": "ip_address",
                "description": "Endereço IP divergente entre as observações.",
            },
        ],
        "unavailable_attributes": [],
    }


def test_creates_reconciliation_assessment(
    db_session,
    reconciliation_records,
):
    asset, observation = reconciliation_records
    reasons = make_reasons()

    assessment = ReconciliationAssessment(
        observation=observation,
        candidate_asset=asset,
        classification=ReconciliationClassification.CONFIRMED,
        reasons=reasons,
    )

    db_session.add(assessment)
    db_session.flush()
    assessment_id = assessment.id

    db_session.expire(assessment)
    persisted_assessment = db_session.get(
        ReconciliationAssessment,
        assessment_id,
    )

    assert persisted_assessment.id is not None
    assert persisted_assessment.observation_id == observation.id
    assert persisted_assessment.candidate_asset_id == asset.id
    assert (
        persisted_assessment.classification
        == ReconciliationClassification.CONFIRMED
    )
    assert persisted_assessment.reasons == reasons
    assert persisted_assessment.evaluated_at is not None


def test_preserves_multiple_assessments_for_same_observation(
    db_session,
    reconciliation_records,
):
    asset, observation = reconciliation_records
    another_asset = Asset()

    db_session.add(another_asset)
    db_session.flush()

    assessments = [
        ReconciliationAssessment(
            observation=observation,
            candidate_asset=asset,
            classification=ReconciliationClassification.PROBABLE,
            reasons={
                "matching_attributes": [
                    {"attribute": "hostname"},
                ],
                "divergent_attributes": [],
                "unavailable_attributes": [
                    {"attribute": "mac_address"},
                ],
            },
        ),
        ReconciliationAssessment(
            observation=observation,
            candidate_asset=another_asset,
            classification=ReconciliationClassification.CONFLICTING,
            reasons={
                "matching_attributes": [
                    {"attribute": "mac_address"},
                ],
                "divergent_attributes": [
                    {"attribute": "hostname"},
                ],
                "unavailable_attributes": [],
            },
        ),
    ]

    db_session.add_all(assessments)
    db_session.flush()

    total = db_session.scalar(
        select(func.count(ReconciliationAssessment.id)).where(
            ReconciliationAssessment.observation_id == observation.id,
        )
    )

    assert total == 2


def test_links_assessment_to_observation_and_candidate_asset(
    db_session,
    reconciliation_records,
):
    asset, observation = reconciliation_records

    assessment = ReconciliationAssessment(
        observation=observation,
        candidate_asset=asset,
        classification=ReconciliationClassification.PROBABLE,
        reasons={
            "matching_attributes": [
                {"attribute": "hostname"},
            ],
            "divergent_attributes": [],
            "unavailable_attributes": [
                {"attribute": "mac_address"},
            ],
        },
    )

    db_session.add(assessment)
    db_session.flush()
    db_session.refresh(asset)
    db_session.refresh(observation)

    assert assessment in asset.reconciliation_assessments
    assert assessment in observation.reconciliation_assessments


def test_preserves_assessments_with_different_classifications(
    db_session,
    reconciliation_records,
):
    asset, observation = reconciliation_records

    previous = ReconciliationAssessment(
        observation=observation,
        candidate_asset=asset,
        classification=ReconciliationClassification.PROBABLE,
        reasons={
            "matching_attributes": [
                {"attribute": "hostname"},
            ],
            "divergent_attributes": [],
            "unavailable_attributes": [
                {"attribute": "mac_address"},
            ],
        },
    )
    db_session.add(previous)
    db_session.flush()

    current = ReconciliationAssessment(
        observation=observation,
        candidate_asset=asset,
        classification=ReconciliationClassification.CONFIRMED,
        reasons={
            "matching_attributes": [
                {"attribute": "hostname"},
                {"attribute": "mac_address"},
            ],
            "divergent_attributes": [],
            "unavailable_attributes": [],
        },
    )
    db_session.add(current)
    db_session.flush()

    db_session.refresh(previous)

    assert previous.classification == ReconciliationClassification.PROBABLE
    assert current.classification == ReconciliationClassification.CONFIRMED
    assert previous.id != current.id


def test_allows_only_one_active_confirmed_decision(
    db_session,
    reconciliation_records,
):
    asset, observation = reconciliation_records

    confirmed = ReconciliationDecision(
        asset_id=asset.id,
        observation_id=observation.id,
        status=ReconciliationDecisionStatus.CONFIRMED,
    )
    db_session.add(confirmed)
    db_session.flush()

    duplicate = ReconciliationDecision(
        asset_id=asset.id,
        observation_id=observation.id,
        status=ReconciliationDecisionStatus.CONFIRMED,
    )

    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(duplicate)
            db_session.flush()

    total = db_session.scalar(
        select(func.count(ReconciliationDecision.id)).where(
            ReconciliationDecision.observation_id == observation.id,
            ReconciliationDecision.status
            == ReconciliationDecisionStatus.CONFIRMED,
            ReconciliationDecision.superseded_by_id.is_(None),
        )
    )

    assert total == 1


def test_allows_pending_and_rejected_decisions(
    db_session,
    reconciliation_records,
):
    asset, observation = reconciliation_records

    decisions = [
        ReconciliationDecision(
            asset=asset,
            observation=observation,
            status=ReconciliationDecisionStatus.PENDING,
        ),
        ReconciliationDecision(
            asset=asset,
            observation=observation,
            status=ReconciliationDecisionStatus.PENDING,
        ),
        ReconciliationDecision(
            asset=asset,
            observation=observation,
            status=ReconciliationDecisionStatus.REJECTED,
        ),
    ]

    db_session.add_all(decisions)
    db_session.flush()

    total = db_session.scalar(
        select(func.count(ReconciliationDecision.id)).where(
            ReconciliationDecision.observation_id == observation.id,
        )
    )

    assert total == 3


def test_allows_replacing_a_confirmed_decision(
    db_session,
    reconciliation_records,
):
    asset, observation = reconciliation_records

    previous = ReconciliationDecision(
        asset=asset,
        observation=observation,
        status=ReconciliationDecisionStatus.CONFIRMED,
    )
    db_session.add(previous)
    db_session.flush()

    replacement = ReconciliationDecision(
        asset=asset,
        observation=observation,
        status=ReconciliationDecisionStatus.PENDING,
    )
    db_session.add(replacement)
    db_session.flush()

    previous.superseded_by_id = replacement.id
    db_session.flush()

    replacement.status = ReconciliationDecisionStatus.CONFIRMED
    db_session.flush()

    db_session.refresh(previous)

    assert previous.superseded_by_id == replacement.id
    assert previous.status == ReconciliationDecisionStatus.CONFIRMED
    assert replacement.status == ReconciliationDecisionStatus.CONFIRMED

    active_total = db_session.scalar(
        select(func.count(ReconciliationDecision.id)).where(
            ReconciliationDecision.observation_id == observation.id,
            ReconciliationDecision.status
            == ReconciliationDecisionStatus.CONFIRMED,
            ReconciliationDecision.superseded_by_id.is_(None),
        )
    )

    assert active_total == 1