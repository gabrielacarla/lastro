from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Asset,
    AssetObservation,
    ReconciliationAssessment,
    ReconciliationDecision,
    ReconciliationDecisionStatus,
)


class DecisionNotFoundError(Exception):
    pass


class DecisionAlreadyFinalizedError(Exception):
    pass


class InvalidDecisionJustificationError(Exception):
    pass


class InvalidSupersessionError(Exception):
    pass


class ActiveConfirmationExistsError(Exception):
    pass


def get_observation(
    db: Session,
    observation_id,
) -> AssetObservation | None:
    return db.get(AssetObservation, observation_id)


def get_assessments(
    db: Session,
    observation_id,
) -> list[ReconciliationAssessment]:
    statement = (
        select(ReconciliationAssessment)
        .where(ReconciliationAssessment.observation_id == observation_id)
        .order_by(ReconciliationAssessment.evaluated_at.desc())
    )

    return list(db.scalars(statement).all())


def get_decisions(
    db: Session,
    observation_id,
) -> list[ReconciliationDecision]:
    statement = (
        select(ReconciliationDecision)
        .where(ReconciliationDecision.observation_id == observation_id)
        .order_by(ReconciliationDecision.created_at.desc())
    )

    return list(db.scalars(statement).all())


def create_pending_decision(
    db: Session,
    observation: AssetObservation,
    asset: Asset,
    justification: str | None = None,
) -> ReconciliationDecision:
    decision = ReconciliationDecision(
        observation=observation,
        asset=asset,
        status=ReconciliationDecisionStatus.PENDING,
        justification=justification,
    )

    db.add(decision)
    db.commit()
    db.refresh(decision)

    return decision


def finalize_decision(
    db: Session,
    decision_id,
    decision_status: ReconciliationDecisionStatus,
    justification: str | None,
    supersedes_decision_id=None,
) -> ReconciliationDecision:
    decision = db.scalar(
        select(ReconciliationDecision)
        .where(ReconciliationDecision.id == decision_id)
        .with_for_update()
    )

    if decision is None:
        raise DecisionNotFoundError

    if decision.status != ReconciliationDecisionStatus.PENDING:
        raise DecisionAlreadyFinalizedError

    if decision_status not in {
        ReconciliationDecisionStatus.CONFIRMED,
        ReconciliationDecisionStatus.REJECTED,
    }:
        raise ValueError("A decision must be confirmed or rejected")

    if not justification or not justification.strip():
        raise InvalidDecisionJustificationError

    if supersedes_decision_id is not None:
        if decision_status != ReconciliationDecisionStatus.CONFIRMED:
            raise InvalidSupersessionError

        previous_decision = db.scalar(
            select(ReconciliationDecision)
            .where(ReconciliationDecision.id == supersedes_decision_id)
            .with_for_update()
        )

        if (
            previous_decision is None
            or previous_decision.observation_id != decision.observation_id
            or previous_decision.status
            != ReconciliationDecisionStatus.CONFIRMED
            or previous_decision.superseded_by_id is not None
        ):
            raise InvalidSupersessionError

        previous_decision.superseded_by_id = decision.id

    elif decision_status == ReconciliationDecisionStatus.CONFIRMED:
        active_confirmation = db.scalar(
            select(ReconciliationDecision.id).where(
                ReconciliationDecision.observation_id == decision.observation_id,
                ReconciliationDecision.status
                == ReconciliationDecisionStatus.CONFIRMED,
                ReconciliationDecision.superseded_by_id.is_(None),
            )
        )

        if active_confirmation is not None:
            raise ActiveConfirmationExistsError

    try:
        if supersedes_decision_id is not None:
            db.flush()

        decision.status = decision_status
        decision.justification = justification.strip()
        decision.decided_at = datetime.now(timezone.utc)

        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(decision)

    return decision