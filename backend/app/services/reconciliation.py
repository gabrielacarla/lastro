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
    matching_attributes = []
    divergent_attributes = []
    unavailable_attributes = []

    attributes = (
        ("hostname", "Hostname"),
        ("mac_address", "Endereço MAC"),
    )

    for attribute, label in attributes:
        observation_value = getattr(observation, attribute, None)
        candidate_value = getattr(candidate_observation, attribute, None)

        if observation_value is None or candidate_value is None:
            unavailable_attributes.append({
                "attribute": attribute,
                "description": f"{label} indisponível em uma das observações.",
            })
            continue

        if (
            observation_value.casefold()
            == candidate_value.casefold()
        ):
            matching_attributes.append({
                "attribute": attribute,
                "description": f"{label} correspondente entre as observações.",
            })
        else:
            divergent_attributes.append({
                "attribute": attribute,
                "description": f"{label} divergente entre as observações.",
            })

    if not matching_attributes:
        return None

    if divergent_attributes:
        classification = ReconciliationClassification.CONFLICTING
    elif unavailable_attributes:
        classification = ReconciliationClassification.PROBABLE
    else:
        classification = ReconciliationClassification.CONFIRMED

    observation_ip = getattr(observation, "ip_address", None)
    candidate_ip = getattr(candidate_observation, "ip_address", None)

    if observation_ip is None or candidate_ip is None:
        unavailable_attributes.append({
            "attribute": "ip_address",
            "description": "Endereço IP indisponível em uma das observações.",
        })
    elif str(observation_ip) == str(candidate_ip):
        matching_attributes.append({
            "attribute": "ip_address",
            "description": "Endereço IP correspondente entre as observações.",
        })
    else:
        divergent_attributes.append({
            "attribute": "ip_address",
            "description": "Endereço IP divergente entre as observações.",
        })

    return classification, {
        "matching_attributes": matching_attributes,
        "divergent_attributes": divergent_attributes,
        "unavailable_attributes": unavailable_attributes,
    }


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