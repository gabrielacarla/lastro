import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import (
    AssetObservation,
    Finding,
    FindingStatus,
    FindingStatusHistory,
    FindingType,
    ReconciliationAssessment,
)
from app.services.finding_status import (
    FindingAlreadyClosedError,
    FindingNotFoundError,
    InvalidFindingStatusReasonError,
    InvalidFindingTransitionError,
    transition_finding_status,
)


router = APIRouter(
    prefix="/findings",
    tags=["Findings"],
)


class FindingStatusUpdate(BaseModel):
    status: FindingStatus
    reason: str | None = Field(default=None, max_length=2000)


def serialize_observation(observation: AssetObservation) -> dict:
    source = observation.data_source

    return {
        "id": str(observation.id),
        "data_source": {
            "id": str(source.id),
            "name": source.name,
            "source_type": source.source_type.value,
        },
        "source_record_id": observation.source_record_id,
        "observed_at": observation.observed_at,
        "hostname": observation.hostname,
        "ip_address": (
            str(observation.ip_address)
            if observation.ip_address is not None
            else None
        ),
        "mac_address": observation.mac_address,
        "operating_system": observation.operating_system,
        "created_at": observation.created_at,
    }


def serialize_finding_summary(finding: Finding) -> dict:
    return {
        "id": str(finding.id),
        "finding_type": finding.finding_type.value,
        "status": finding.status.value,
        "title": finding.title,
        "description": finding.description,
        "first_detected_at": finding.first_detected_at,
        "last_detected_at": finding.last_detected_at,
        "resolved_at": finding.resolved_at,
        "dismissed_at": finding.dismissed_at,
        "recurrence_of_id": (
            str(finding.recurrence_of_id)
            if finding.recurrence_of_id
            else None
        ),
    }


def serialize_assessment(assessment: ReconciliationAssessment) -> dict:
    candidate_asset = assessment.candidate_asset

    return {
        "id": str(assessment.id),
        "classification": assessment.classification.value,
        "reasons": assessment.reasons,
        "evaluated_at": assessment.evaluated_at,
        "candidate_asset": {
            "id": str(candidate_asset.id),
            "label": candidate_asset.label,
        },
        "observation": serialize_observation(assessment.observation),
        "candidate_observation": (
            serialize_observation(assessment.candidate_observation)
            if assessment.candidate_observation is not None
            else None
        ),
    }


def serialize_status_history(entry: FindingStatusHistory) -> dict:
    return {
        "id": str(entry.id),
        "previous_status": (
            entry.previous_status.value
            if entry.previous_status is not None
            else None
        ),
        "new_status": entry.new_status.value,
        "changed_at": entry.changed_at,
        "reason": entry.reason,
    }


def serialize_finding_detail(finding: Finding) -> dict:
    return {
        **serialize_finding_summary(finding),
        "identity_key": finding.identity_key,
        "created_at": finding.created_at,
        "updated_at": finding.updated_at,
        "observations": [
            serialize_observation(observation)
            for observation in finding.observations
        ],
        "assessments": [
            serialize_assessment(assessment)
            for assessment in finding.assessments
        ],
        "status_history": [
            serialize_status_history(entry)
            for entry in finding.status_history
        ],
        "recurrence_of": (
            serialize_finding_summary(finding.recurrence_of)
            if finding.recurrence_of is not None
            else None
        ),
        "recurrences": [
            serialize_finding_summary(recurrence)
            for recurrence in finding.recurrences
        ],
    }


def finding_detail_query():
    return (
        select(Finding)
        .options(
            selectinload(Finding.observations).selectinload(
                AssetObservation.data_source
            ),
            selectinload(Finding.assessments).selectinload(
                ReconciliationAssessment.observation
            ).selectinload(AssetObservation.data_source),
            selectinload(Finding.assessments).selectinload(
                ReconciliationAssessment.candidate_observation
            ).selectinload(AssetObservation.data_source),
            selectinload(Finding.assessments).selectinload(
                ReconciliationAssessment.candidate_asset
            ),
            selectinload(Finding.status_history),
            selectinload(Finding.recurrence_of),
            selectinload(Finding.recurrences),
        )
    )


@router.get("")
def list_findings(
    status: FindingStatus | None = None,
    finding_type: FindingType | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    if start_date is not None and end_date is not None:
        if start_date > end_date:
            raise HTTPException(
                status_code=422,
                detail="A data inicial não pode ser posterior à data final.",
            )

    filters = []

    if status is not None:
        filters.append(Finding.status == status)

    if finding_type is not None:
        filters.append(Finding.finding_type == finding_type)

    if start_date is not None:
        filters.append(Finding.last_detected_at >= start_date)

    if end_date is not None:
        filters.append(Finding.last_detected_at <= end_date)

    total = db.scalar(
        select(func.count()).select_from(Finding).where(*filters)
    )

    findings = db.scalars(
        select(Finding)
        .where(*filters)
        .order_by(
            Finding.last_detected_at.desc(),
            Finding.id.desc(),
        )
        .limit(limit)
        .offset(offset)
    ).all()

    return {
        "items": [
            serialize_finding_summary(finding)
            for finding in findings
        ],
        "total": total or 0,
        "limit": limit,
        "offset": offset,
    }


@router.get("/{finding_id}")
def get_finding(
    finding_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    finding = db.scalar(
        finding_detail_query().where(Finding.id == finding_id)
    )

    if finding is None:
        raise HTTPException(
            status_code=404,
            detail="Finding não encontrado.",
        )

    return serialize_finding_detail(finding)


@router.patch("/{finding_id}/status")
def update_finding_status(
    finding_id: uuid.UUID,
    payload: FindingStatusUpdate,
    db: Session = Depends(get_db),
):
    try:
        finding = transition_finding_status(
            db,
            finding_id=finding_id,
            new_status=payload.status,
            reason=payload.reason,
        )

        db.commit()
        db.refresh(finding)

    except FindingNotFoundError as exc:
        db.rollback()
        raise HTTPException(
            status_code=404,
            detail="Finding não encontrado.",
        ) from exc

    except FindingAlreadyClosedError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="O Finding já está encerrado.",
        ) from exc

    except InvalidFindingTransitionError as exc:
        db.rollback()
        raise HTTPException(
            status_code=422,
            detail="Transição de status inválida.",
        ) from exc

    except InvalidFindingStatusReasonError as exc:
        db.rollback()
        raise HTTPException(
            status_code=422,
            detail="A justificativa é obrigatória e deve ter até 2000 caracteres.",
        ) from exc

    return serialize_finding_summary(finding)