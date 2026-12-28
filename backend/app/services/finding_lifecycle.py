from sqlalchemy import select
from sqlalchemy.orm import Session, aliased

from app.models import (
    Finding,
    FindingStatus,
    FindingStatusHistory,
    FindingType,
    ReconciliationAssessment,
)
from app.services.finding_identity import (
    IDENTITY_ATTRIBUTES,
    generate_identity_key,
)


ATTRIBUTE_LABELS = {
    "hostname": "hostname",
    "mac_address": "endereço MAC",
}


def _build_description(
    attribute: str,
    observed_value: str,
    reference_value: str,
) -> str:
    label = ATTRIBUTE_LABELS[attribute]

    return (
        f"O {label} informado na nova observação diverge\n"
        f"do {label} registrado na observação de referência.\n\n"
        f"Valor observado: {observed_value}\n"
        f"Valor de referência: {reference_value}"
    )


def _register_initial_status(
    db: Session,
    finding: Finding,
) -> None:
    db.flush()

    db.add(
        FindingStatusHistory(
            finding=finding,
            previous_status=None,
            new_status=FindingStatus.OPEN,
            changed_at=finding.created_at,
            reason=None,
        )
    )


def process_reconciliation_assessment(
    db: Session,
    assessment: ReconciliationAssessment,
) -> list[Finding]:
    if assessment.candidate_observation is None:
        return []

    divergent_attributes = assessment.reasons.get(
        "divergent_attributes",
        [],
    )

    findings = []

    for divergence in divergent_attributes:
        attribute = divergence.get("attribute")

        if attribute not in IDENTITY_ATTRIBUTES:
            continue

        observed_value = getattr(
            assessment.observation,
            attribute,
            None,
        )
        reference_value = getattr(
            assessment.candidate_observation,
            attribute,
            None,
        )

        if observed_value is None or reference_value is None:
            continue

        identity_key = generate_identity_key(
            FindingType.ASSET_IDENTITY_CONFLICT,
            assessment.candidate_asset_id,
            attribute,
        )

        finding = db.scalar(
            select(Finding).where(
                Finding.identity_key == identity_key,
                Finding.status == FindingStatus.OPEN,
            )
        )

        description = _build_description(
            attribute,
            str(observed_value),
            str(reference_value),
        )

        if finding is None:
            successor = aliased(Finding)

            previous_finding = db.scalar(
                select(Finding)
                .where(
                    Finding.identity_key == identity_key,
                    ~select(successor.id)
                    .where(successor.recurrence_of_id == Finding.id)
                    .exists(),
                )
                .order_by(
                    Finding.created_at.desc(),
                    Finding.id.desc(),
                )
                .limit(1)
            )

            finding = Finding(
                finding_type=FindingType.ASSET_IDENTITY_CONFLICT,
                identity_key=identity_key,
                title=f"Conflito de identidade | {attribute}",
                description=description,
                first_detected_at=assessment.evaluated_at,
                last_detected_at=assessment.evaluated_at,
                recurrence_of_id=(
                    previous_finding.id
                    if previous_finding is not None
                    else None
                ),
            )
            db.add(finding)
            _register_initial_status(db, finding)
        else:
            finding.description = description
            finding.last_detected_at = assessment.evaluated_at

        if assessment not in finding.assessments:
            finding.assessments.append(assessment)

        if assessment.observation not in finding.observations:
            finding.observations.append(assessment.observation)

        findings.append(finding)

    return findings