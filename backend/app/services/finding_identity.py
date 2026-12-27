import hashlib
import json
import uuid

from app.models.enums import FindingType


IDENTITY_ATTRIBUTES = frozenset({
    "hostname",
    "mac_address",
})


def generate_identity_key(
    finding_type: FindingType,
    asset_id: uuid.UUID,
    attribute: str,
) -> str:
    if finding_type != FindingType.ASSET_IDENTITY_CONFLICT:
        raise ValueError(
            "Unsupported finding type for identity generation."
        )

    if not isinstance(asset_id, uuid.UUID):
        raise ValueError("asset_id must be a UUID.")

    normalized_attribute = attribute.strip().casefold()

    if normalized_attribute not in IDENTITY_ATTRIBUTES:
        raise ValueError("Unsupported identity attribute.")

    identity_components = [
        finding_type.value,
        str(asset_id),
        normalized_attribute,
    ]

    canonical_identity = json.dumps(
        identity_components,
        ensure_ascii=True,
        separators=(",", ":"),
    )

    return hashlib.sha256(
        canonical_identity.encode("utf-8")
    ).hexdigest()