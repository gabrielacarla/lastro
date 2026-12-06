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