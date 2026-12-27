from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Asset, ReconciliationDecisionStatus
from app.services.reconciliation_decisions import (
    ActiveConfirmationExistsError,
    DecisionAlreadyFinalizedError,
    DecisionNotFoundError,
    InvalidDecisionJustificationError,
    InvalidSupersessionError,
    create_pending_decision,
    finalize_decision,
    get_assessments,
    get_decisions,
    get_observation,
)


router = APIRouter(
    prefix="/reconciliation",
    tags=["Reconciliation"],
)


class CreateDecisionRequest(BaseModel):
    observation_id: UUID
    asset_id: UUID
    justification: str | None = Field(default=None, max_length=2000)


class UpdateDecisionRequest(BaseModel):
    status: ReconciliationDecisionStatus
    justification: str | None = Field(default=None, max_length=2000)
    supersedes_decision_id: UUID | None = None


def serialize_decision(decision):
    return {
        "id": decision.id,
        "observation_id": decision.observation_id,
        "asset_id": decision.asset_id,
        "status": decision.status.value,
        "justification": decision.justification,
        "decided_at": decision.decided_at,
        "superseded_by_id": decision.superseded_by_id,
        "created_at": decision.created_at,
    }


@router.get("/observations/{observation_id}/assessments")
def list_assessments(
    observation_id: UUID,
    db: Session = Depends(get_db),
):
    observation = get_observation(db, observation_id)

    if observation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Observation not found",
        )

    assessments = get_assessments(db, observation_id)

    return [
        {
            "id": assessment.id,
            "observation_id": assessment.observation_id,
            "candidate_asset_id": assessment.candidate_asset_id,
            "candidate_observation_id": assessment.candidate_observation_id,
            "classification": assessment.classification.value,
            "reasons": assessment.reasons,
            "evaluated_at": assessment.evaluated_at,
        }
        for assessment in assessments
    ]


@router.get("/observations/{observation_id}/decisions")
def list_decisions(
    observation_id: UUID,
    db: Session = Depends(get_db),
):
    observation = get_observation(db, observation_id)

    if observation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Observation not found",
        )

    decisions = get_decisions(db, observation_id)

    return [serialize_decision(decision) for decision in decisions]


@router.post("/decisions", status_code=status.HTTP_201_CREATED)
def create_decision(
    payload: CreateDecisionRequest,
    db: Session = Depends(get_db),
):
    observation = get_observation(db, payload.observation_id)

    if observation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Observation not found",
        )

    asset = db.get(Asset, payload.asset_id)

    if asset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Asset not found",
        )

    decision = create_pending_decision(
        db=db,
        observation=observation,
        asset=asset,
        justification=payload.justification,
    )

    return serialize_decision(decision)


@router.patch("/decisions/{decision_id}")
def update_decision(
    decision_id: UUID,
    payload: UpdateDecisionRequest,
    db: Session = Depends(get_db),
):
    try:
        decision = finalize_decision(
            db=db,
            decision_id=decision_id,
            decision_status=payload.status,
            justification=payload.justification,
            supersedes_decision_id=payload.supersedes_decision_id,
        )
    except DecisionNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Decision not found",
        )
    except DecisionAlreadyFinalizedError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Decision has already been finalized",
        )
    except InvalidDecisionJustificationError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="A non-empty justification is required",
        )
    except InvalidSupersessionError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The decision to supersede is invalid",
        )
    except ActiveConfirmationExistsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An active confirmation already exists",
        )
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="A decision must be confirmed or rejected",
        )

    return serialize_decision(decision)