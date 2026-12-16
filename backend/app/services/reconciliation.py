import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import (
    AssetObservation,
    ReconciliationClassification,
    ReconciliationDecision,
    ReconciliationDecisionStatus,
)


def compare_observations(
    observation,
    candidate_observation,
):
    matching_hostname = (
        observation.hostname is not None
        and candidate_observation.hostname is not None
        and observation.hostname.casefold()
        == candidate_observation.hostname.casefold()
    )

    matching_mac = (
        observation.mac_address is not None
        and candidate_observation.mac_address is not None
        and observation.mac_address.casefold()
        == candidate_observation.mac_address.casefold()
    )

    matching_ip = (
        observation.ip_address is not None
        and candidate_observation.ip_address is not None
        and str(observation.ip_address)
        == str(candidate_observation.ip_address)
    )

    if not matching_hostname and not matching_mac:
        return None

    reasons = []

    if matching_hostname:
        reasons.append({
            "attribute": "hostname",
            "description": "Hostname correspondente entre as observações.",
        })

    if matching_mac:
        reasons.append({
            "attribute": "mac_address",
            "description": "Endereço MAC correspondente entre as observações.",
        })

    if matching_ip:
        reasons.append({
            "attribute": "ip_address",
            "description": "Endereço IP correspondente entre as observações.",
        })

    if matching_hostname and matching_mac:
        classification = ReconciliationClassification.CONFIRMED
    else:
        classification = ReconciliationClassification.PROBABLE

    return classification, reasons


def find_candidate_observations(
    db: Session,
    observation: AssetObservation,
) -> dict[uuid.UUID, list[AssetObservation]]:
    matching_identifiers = []

    if observation.hostname and observation.hostname.strip():
        matching_identifiers.append(
            func.lower(AssetObservation.hostname)
            == observation.hostname.strip().casefold()
        )

    if observation.mac_address and observation.mac_address.strip():
        matching_identifiers.append(
            func.lower(AssetObservation.mac_address)
            == observation.mac_address.strip().casefold()
        )

    if not matching_identifiers:
        return {}

    query = (
        select(
            ReconciliationDecision.asset_id,
            AssetObservation,
        )
        .join(
            AssetObservation,
            AssetObservation.id == ReconciliationDecision.observation_id,
        )
        .where(
            ReconciliationDecision.status
            == ReconciliationDecisionStatus.CONFIRMED,
            ReconciliationDecision.superseded_by_id.is_(None),
            or_(*matching_identifiers),
        )
    )

    observation_id = getattr(observation, "id", None)

    if observation_id is not None:
        query = query.where(AssetObservation.id != observation_id)

    query = query.order_by(
        ReconciliationDecision.asset_id,
        AssetObservation.observed_at.asc().nulls_last(),
        AssetObservation.created_at.asc(),
    )

    candidates = {}

    for asset_id, candidate_observation in db.execute(query):
        candidates.setdefault(asset_id, []).append(candidate_observation)

    return candidates