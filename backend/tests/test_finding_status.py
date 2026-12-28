import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Finding, FindingStatus, FindingType
from app.models.finding_status_history import FindingStatusHistory
from app.services.finding_status import (
    FindingAlreadyClosedError,
    FindingNotFoundError,
    InvalidFindingStatusReasonError,
    InvalidFindingTransitionError,
    transition_finding_status,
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
def open_finding(db_session):
    finding = Finding(
        finding_type=FindingType.ASSET_IDENTITY_CONFLICT,
        identity_key=uuid.uuid4().hex.ljust(64, "a"),
        title="Conflito de identidade",
        description="Foram encontradas informações divergentes.",
    )

    db_session.add(finding)
    db_session.flush()

    return finding


def get_history(db_session, finding_id):
    return list(
        db_session.scalars(
            select(FindingStatusHistory)
            .where(FindingStatusHistory.finding_id == finding_id)
        ).all()
    )


@pytest.mark.parametrize(
    ("new_status", "timestamp_field"),
    [
        (FindingStatus.RESOLVED, "resolved_at"),
        (FindingStatus.DISMISSED, "dismissed_at"),
    ],
)
def test_transitions_open_finding_and_records_history(
    db_session,
    open_finding,
    new_status,
    timestamp_field,
):
    finding = transition_finding_status(
        db=db_session,
        finding_id=open_finding.id,
        new_status=new_status,
        reason="  Divergência analisada e encerrada.  ",
    )

    db_session.flush()

    history = get_history(db_session, finding.id)

    assert finding.status == new_status
    assert getattr(finding, timestamp_field) is not None
    assert finding.resolved_at is None if new_status == FindingStatus.DISMISSED else finding.dismissed_at is None

    assert len(history) == 1
    assert history[0].previous_status == FindingStatus.OPEN
    assert history[0].new_status == new_status
    assert history[0].reason == "Divergência analisada e encerrada."
    assert history[0].changed_at == getattr(finding, timestamp_field)


def test_rejects_nonexistent_finding(db_session):
    with pytest.raises(FindingNotFoundError):
        transition_finding_status(
            db=db_session,
            finding_id=uuid.uuid4(),
            new_status=FindingStatus.RESOLVED,
            reason="Análise concluída.",
        )


@pytest.mark.parametrize(
    "reason",
    [
        None,
        "",
        "   ",
        "x" * 2001,
    ],
)
def test_rejects_invalid_reason(
    db_session,
    open_finding,
    reason,
):
    with pytest.raises(InvalidFindingStatusReasonError):
        transition_finding_status(
            db=db_session,
            finding_id=open_finding.id,
            new_status=FindingStatus.RESOLVED,
            reason=reason,
        )

    assert open_finding.status == FindingStatus.OPEN
    assert get_history(db_session, open_finding.id) == []


@pytest.mark.parametrize(
    "new_status",
    [
        FindingStatus.OPEN,
        "INVALID",
        None,
    ],
)
def test_rejects_invalid_transition(
    db_session,
    open_finding,
    new_status,
):
    with pytest.raises(InvalidFindingTransitionError):
        transition_finding_status(
            db=db_session,
            finding_id=open_finding.id,
            new_status=new_status,
            reason="Análise concluída.",
        )

    assert open_finding.status == FindingStatus.OPEN
    assert get_history(db_session, open_finding.id) == []


@pytest.mark.parametrize(
    "closed_status",
    [
        FindingStatus.RESOLVED,
        FindingStatus.DISMISSED,
    ],
)
def test_rejects_transition_from_closed_finding(
    db_session,
    open_finding,
    closed_status,
):
    from datetime import datetime, timezone

    open_finding.status = closed_status

    if closed_status == FindingStatus.RESOLVED:
        open_finding.resolved_at = datetime.now(timezone.utc)
    else:
        open_finding.dismissed_at = datetime.now(timezone.utc)

    db_session.flush()

    with pytest.raises(FindingAlreadyClosedError):
        transition_finding_status(
            db=db_session,
            finding_id=open_finding.id,
            new_status=FindingStatus.RESOLVED,
            reason="Nova tentativa de encerramento.",
        )

    assert get_history(db_session, open_finding.id) == []


def test_service_does_not_commit_transaction(
    db_session,
    open_finding,
):
    transition_finding_status(
        db=db_session,
        finding_id=open_finding.id,
        new_status=FindingStatus.RESOLVED,
        reason="Análise concluída.",
    )

    assert db_session.in_transaction()