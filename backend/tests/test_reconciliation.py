import uuid
from types import SimpleNamespace

import pytest
from sqlalchemy.orm import Session

from app.database import engine
from app.models import (
    Asset,
    AssetObservation,
    DataSource,
    DataSourceType,
    ReconciliationClassification,
    ReconciliationDecision,
    ReconciliationDecisionStatus,
)
from app.services.reconciliation import (
    compare_observations,
    find_candidate_observations,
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
def data_source(db_session):
    source = DataSource(
        name=f"Fonte de teste {uuid.uuid4().hex[:8]}",
        source_type=DataSourceType.INVENTORY,
    )

    db_session.add(source)
    db_session.flush()

    return source


def make_observation(
    *,
    hostname=None,
    mac_address=None,
    ip_address=None,
    operating_system=None,
    observed_at=None,
):
    return SimpleNamespace(
        hostname=hostname,
        mac_address=mac_address,
        ip_address=ip_address,
        operating_system=operating_system,
        observed_at=observed_at,
    )


def create_observation(
    db_session,
    data_source,
    *,
    hostname=None,
    mac_address=None,
    ip_address=None,
):
    observation = AssetObservation(
        data_source=data_source,
        hostname=hostname,
        mac_address=mac_address,
        ip_address=ip_address,
        raw_data={},
    )

    db_session.add(observation)
    db_session.flush()

    return observation


def create_confirmed_decision(
    db_session,
    asset,
    observation,
):
    decision = ReconciliationDecision(
        asset=asset,
        observation=observation,
        status=ReconciliationDecisionStatus.CONFIRMED,
    )

    db_session.add(decision)
    db_session.flush()

    return decision


def test_confirms_matching_hostname_and_mac_despite_ip_change():
    observation = make_observation(
        hostname="pc-01",
        mac_address="aa:bb:cc:dd:ee:01",
        ip_address="192.0.2.25",
    )
    candidate = make_observation(
        hostname="pc-01",
        mac_address="aa:bb:cc:dd:ee:01",
        ip_address="192.0.2.10",
    )

    result = compare_observations(observation, candidate)

    assert result is not None

    classification, reasons = result

    assert classification == ReconciliationClassification.CONFIRMED
    assert {
        item["attribute"]
        for item in reasons["matching_attributes"]
    } == {"hostname", "mac_address"}
    assert {
        item["attribute"]
        for item in reasons["divergent_attributes"]
    } == {"ip_address"}
    assert reasons["unavailable_attributes"] == []


def test_returns_conflicting_when_hostname_matches_but_mac_differs():
    observation = make_observation(
        hostname="pc-01",
        mac_address="aa:bb:cc:dd:ee:02",
    )
    candidate = make_observation(
        hostname="pc-01",
        mac_address="aa:bb:cc:dd:ee:01",
    )

    result = compare_observations(observation, candidate)

    assert result is not None

    classification, reasons = result

    assert classification == ReconciliationClassification.CONFLICTING
    assert {
        item["attribute"]
        for item in reasons["matching_attributes"]
    } == {"hostname"}
    assert {
        item["attribute"]
        for item in reasons["divergent_attributes"]
    } == {"mac_address"}


def test_returns_conflicting_when_mac_matches_but_hostname_differs():
    observation = make_observation(
        hostname="pc-02",
        mac_address="aa:bb:cc:dd:ee:02",
    )
    candidate = make_observation(
        hostname="pc-01",
        mac_address="aa:bb:cc:dd:ee:02",
    )

    result = compare_observations(observation, candidate)

    assert result is not None

    classification, reasons = result

    assert classification == ReconciliationClassification.CONFLICTING
    assert {
        item["attribute"]
        for item in reasons["matching_attributes"]
    } == {"mac_address"}
    assert {
        item["attribute"]
        for item in reasons["divergent_attributes"]
    } == {"hostname"}


def test_returns_probable_when_hostname_matches_and_mac_is_unavailable():
    observation = make_observation(
        hostname="pc-01",
        mac_address=None,
    )
    candidate = make_observation(
        hostname="pc-01",
        mac_address="aa:bb:cc:dd:ee:01",
    )

    result = compare_observations(observation, candidate)

    assert result is not None

    classification, reasons = result

    assert classification == ReconciliationClassification.PROBABLE
    assert {
        item["attribute"]
        for item in reasons["matching_attributes"]
    } == {"hostname"}
    assert {
        item["attribute"]
        for item in reasons["unavailable_attributes"]
    } == {"mac_address", "ip_address"}


def test_returns_probable_when_mac_matches_and_hostname_is_unavailable():
    observation = make_observation(
        hostname=None,
        mac_address="aa:bb:cc:dd:ee:01",
    )
    candidate = make_observation(
        hostname="pc-01",
        mac_address="aa:bb:cc:dd:ee:01",
    )

    result = compare_observations(observation, candidate)

    assert result is not None

    classification, reasons = result

    assert classification == ReconciliationClassification.PROBABLE
    assert {
        item["attribute"]
        for item in reasons["matching_attributes"]
    } == {"mac_address"}
    assert {
        item["attribute"]
        for item in reasons["unavailable_attributes"]
    } == {"hostname", "ip_address"}


def test_does_not_evaluate_observations_with_only_matching_ip():
    observation = make_observation(
        ip_address="192.0.2.10",
    )
    candidate = make_observation(
        ip_address="192.0.2.10",
    )

    result = compare_observations(observation, candidate)

    assert result is None


def test_does_not_evaluate_observations_without_matching_identifiers():
    observation = make_observation(
        hostname="pc-01",
        mac_address="aa:bb:cc:dd:ee:01",
        ip_address="192.0.2.10",
    )
    candidate = make_observation(
        hostname="pc-02",
        mac_address="aa:bb:cc:dd:ee:02",
        ip_address="192.0.2.20",
    )

    result = compare_observations(observation, candidate)

    assert result is None


def test_does_not_evaluate_when_no_principal_identifier_matches():
    observation = make_observation(
        hostname="pc-01",
        mac_address=None,
    )
    candidate = make_observation(
        hostname="pc-02",
        mac_address=None,
    )

    result = compare_observations(observation, candidate)

    assert result is None


def test_records_matching_ip_without_affecting_classification():
    observation = make_observation(
        hostname="pc-01",
        mac_address="aa:bb:cc:dd:ee:01",
        ip_address="192.0.2.10",
    )
    candidate = make_observation(
        hostname="pc-01",
        mac_address="aa:bb:cc:dd:ee:01",
        ip_address="192.0.2.10",
    )

    result = compare_observations(observation, candidate)

    assert result is not None

    classification, reasons = result

    assert classification == ReconciliationClassification.CONFIRMED
    assert {
        item["attribute"]
        for item in reasons["matching_attributes"]
    } == {"hostname", "mac_address", "ip_address"}


def test_records_unavailable_ip_without_affecting_classification():
    observation = make_observation(
        hostname="pc-01",
        mac_address="aa:bb:cc:dd:ee:01",
        ip_address=None,
    )
    candidate = make_observation(
        hostname="pc-01",
        mac_address="aa:bb:cc:dd:ee:01",
        ip_address="192.0.2.10",
    )

    result = compare_observations(observation, candidate)

    assert result is not None

    classification, reasons = result

    assert classification == ReconciliationClassification.CONFIRMED
    assert {
        item["attribute"]
        for item in reasons["unavailable_attributes"]
    } == {"ip_address"}


def test_finds_active_confirmed_observations_grouped_by_asset(
    db_session,
    data_source,
):
    observation = create_observation(
        db_session,
        data_source,
        hostname="pc-01",
        mac_address="aa:bb:cc:dd:ee:01",
    )

    first_asset = Asset()
    second_asset = Asset()

    db_session.add_all([first_asset, second_asset])
    db_session.flush()

    first_candidate = create_observation(
        db_session,
        data_source,
        hostname="pc-01",
    )
    second_candidate = create_observation(
        db_session,
        data_source,
        mac_address="aa:bb:cc:dd:ee:01",
    )
    third_candidate = create_observation(
        db_session,
        data_source,
        hostname="pc-01",
    )

    create_confirmed_decision(
        db_session,
        first_asset,
        first_candidate,
    )
    create_confirmed_decision(
        db_session,
        first_asset,
        second_candidate,
    )
    create_confirmed_decision(
        db_session,
        second_asset,
        third_candidate,
    )

    candidates = find_candidate_observations(
        db_session,
        observation,
    )

    assert set(candidates) == {
        first_asset.id,
        second_asset.id,
    }
    assert {
        item.id for item in candidates[first_asset.id]
    } == {
        first_candidate.id,
        second_candidate.id,
    }
    assert [
        item.id for item in candidates[second_asset.id]
    ] == [third_candidate.id]


def test_ignores_pending_rejected_and_superseded_decisions(
    db_session,
    data_source,
):
    observation = create_observation(
        db_session,
        data_source,
        hostname="pc-01",
    )

    pending_asset = Asset()
    rejected_asset = Asset()
    superseded_asset = Asset()

    db_session.add_all([
        pending_asset,
        rejected_asset,
        superseded_asset,
    ])
    db_session.flush()

    pending_observation = create_observation(
        db_session,
        data_source,
        hostname="pc-01",
    )
    rejected_observation = create_observation(
        db_session,
        data_source,
        hostname="pc-01",
    )
    superseded_observation = create_observation(
        db_session,
        data_source,
        hostname="pc-01",
    )

    pending = ReconciliationDecision(
        asset=pending_asset,
        observation=pending_observation,
        status=ReconciliationDecisionStatus.PENDING,
    )
    rejected = ReconciliationDecision(
        asset=rejected_asset,
        observation=rejected_observation,
        status=ReconciliationDecisionStatus.REJECTED,
    )
    previous = ReconciliationDecision(
        asset=superseded_asset,
        observation=superseded_observation,
        status=ReconciliationDecisionStatus.CONFIRMED,
    )
    replacement = ReconciliationDecision(
        asset=superseded_asset,
        observation=superseded_observation,
        status=ReconciliationDecisionStatus.PENDING,
    )

    db_session.add_all([
        pending,
        rejected,
        previous,
        replacement,
    ])
    db_session.flush()

    previous.superseded_by_id = replacement.id
    db_session.flush()

    candidates = find_candidate_observations(
        db_session,
        observation,
    )

    assert candidates == {}


def test_does_not_return_the_observation_being_evaluated(
    db_session,
    data_source,
):
    asset = Asset()
    db_session.add(asset)
    db_session.flush()

    observation = create_observation(
        db_session,
        data_source,
        hostname="pc-01",
    )

    create_confirmed_decision(
        db_session,
        asset,
        observation,
    )

    candidates = find_candidate_observations(
        db_session,
        observation,
    )

    assert candidates == {}


def test_does_not_search_candidates_using_only_ip(
    db_session,
    data_source,
):
    asset = Asset()
    db_session.add(asset)
    db_session.flush()

    candidate = create_observation(
        db_session,
        data_source,
        ip_address="192.0.2.10",
    )
    create_confirmed_decision(
        db_session,
        asset,
        candidate,
    )

    observation = create_observation(
        db_session,
        data_source,
        ip_address="192.0.2.10",
    )

    candidates = find_candidate_observations(
        db_session,
        observation,
    )

    assert candidates == {}