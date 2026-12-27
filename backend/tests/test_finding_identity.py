import uuid

import pytest

from app.models import FindingType
from app.services.finding_identity import generate_identity_key


def test_generates_sha256_identity_key():
    asset_id = uuid.uuid4()

    identity_key = generate_identity_key(
        FindingType.ASSET_IDENTITY_CONFLICT,
        asset_id,
        "hostname",
    )

    assert len(identity_key) == 64
    assert all(character in "0123456789abcdef" for character in identity_key)


def test_generates_same_key_for_same_identity():
    asset_id = uuid.uuid4()

    first_key = generate_identity_key(
        FindingType.ASSET_IDENTITY_CONFLICT,
        asset_id,
        "hostname",
    )
    second_key = generate_identity_key(
        FindingType.ASSET_IDENTITY_CONFLICT,
        asset_id,
        "hostname",
    )

    assert first_key == second_key


def test_generates_different_keys_for_different_assets():
    first_key = generate_identity_key(
        FindingType.ASSET_IDENTITY_CONFLICT,
        uuid.uuid4(),
        "hostname",
    )
    second_key = generate_identity_key(
        FindingType.ASSET_IDENTITY_CONFLICT,
        uuid.uuid4(),
        "hostname",
    )

    assert first_key != second_key


def test_generates_different_keys_for_different_attributes():
    asset_id = uuid.uuid4()

    hostname_key = generate_identity_key(
        FindingType.ASSET_IDENTITY_CONFLICT,
        asset_id,
        "hostname",
    )
    mac_address_key = generate_identity_key(
        FindingType.ASSET_IDENTITY_CONFLICT,
        asset_id,
        "mac_address",
    )

    assert hostname_key != mac_address_key


def test_normalizes_attribute_before_generating_key():
    asset_id = uuid.uuid4()

    original_key = generate_identity_key(
        FindingType.ASSET_IDENTITY_CONFLICT,
        asset_id,
        "hostname",
    )
    normalized_key = generate_identity_key(
        FindingType.ASSET_IDENTITY_CONFLICT,
        asset_id,
        " HOSTNAME ",
    )

    assert original_key == normalized_key


def test_rejects_unsupported_finding_type():
    with pytest.raises(ValueError):
        generate_identity_key(
            FindingType.ASSET_NOT_IN_INVENTORY,
            uuid.uuid4(),
            "hostname",
        )


def test_rejects_non_uuid_asset_id():
    with pytest.raises(ValueError):
        generate_identity_key(
            FindingType.ASSET_IDENTITY_CONFLICT,
            "not-a-uuid",
            "hostname",
        )


def test_rejects_unsupported_attribute():
    with pytest.raises(ValueError):
        generate_identity_key(
            FindingType.ASSET_IDENTITY_CONFLICT,
            uuid.uuid4(),
            "ip_address",
        )