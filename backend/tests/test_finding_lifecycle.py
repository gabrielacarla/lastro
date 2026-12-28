import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine
from app.models import (
    Asset,
    AssetObservation,
    DataSource,
    DataSourceType,
    Finding,
    FindingStatus,
    FindingStatusHistory,
    FindingType,
    ReconciliationAssessment,
    ReconciliationClassification,
)
from app.services.finding_identity import generate_identity_key
from app.services.finding_lifecycle import process_reconciliation_assessment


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
def reconciliation_context(db_session):
    data_source = DataSource(
        name=f"Fonte de teste {uuid.uuid4().hex[:8]}",
        source_type=DataSourceType.INVENTORY,
    )
    asset = Asset()

    reference_observation = AssetObservation(
        data_source=data_source,
        hostname="server-01",
        mac_address="00:11:22:33:44:55",
        ip_address="192.168.1.10",
        raw_data={},
    )

    db_session.add_all([
        data_source,
        asset,
        reference_observation,
    ])
    db_session.flush()

    return {
        "asset": asset,
        "reference_observation": reference_observation,
        "data_source": data_source,
    }


def create_assessment(
    db_session,
    reconciliation_context,
    divergent_attributes,
    observed_values=None,
    evaluated_at=None,
):
    observed_values = observed_values or {}

    observation = AssetObservation(
        data_source=reconciliation_context["data_source"],
        hostname=observed_values.get("hostname", "server-02"),
        mac_address=observed_values.get(
            "mac_address",
            "AA:BB:CC:DD:EE:FF",
        ),
        ip_address=observed_values.get(
            "ip_address",
            "192.168.1.20",
        ),
        raw_data={},
    )

    assessment = ReconciliationAssessment(
        observation=observation,
        candidate_asset=reconciliation_context["asset"],
        candidate_observation=(
            reconciliation_context["reference_observation"]
        ),
        classification=ReconciliationClassification.CONFLICTING,
        reasons={
            "matching_attributes": [],
            "divergent_attributes": [
                {"attribute": attribute}
                for attribute in divergent_attributes
            ],
            "unavailable_attributes": [],
        },
        evaluated_at=evaluated_at or datetime.now(timezone.utc),
    )

    db_session.add(assessment)
    db_session.flush()

    return assessment


def test_creates_finding_for_divergent_hostname(
    db_session,
    reconciliation_context,
):
    assessment = create_assessment(
        db_session,
        reconciliation_context,
        ["hostname"],
    )

    findings = process_reconciliation_assessment(
        db_session,
        assessment,
    )
    db_session.flush()

    assert len(findings) == 1

    finding = findings[0]

    assert finding.finding_type == FindingType.ASSET_IDENTITY_CONFLICT
    assert finding.status == FindingStatus.OPEN
    assert finding.identity_key == generate_identity_key(
        FindingType.ASSET_IDENTITY_CONFLICT,
        reconciliation_context["asset"].id,
        "hostname",
    )
    assert finding.title == "Conflito de identidade | hostname"
    assert finding.description == (
        "O hostname informado na nova observação diverge\n"
        "do hostname registrado na observação de referência.\n\n"
        "Valor observado: server-02\n"
        "Valor de referência: server-01"
    )
    assert assessment in finding.assessments
    assert assessment.observation in finding.observations
    assert assessment.candidate_observation not in finding.observations


def test_creates_finding_for_divergent_mac_address(
    db_session,
    reconciliation_context,
):
    assessment = create_assessment(
        db_session,
        reconciliation_context,
        ["mac_address"],
    )

    findings = process_reconciliation_assessment(
        db_session,
        assessment,
    )
    db_session.flush()

    assert len(findings) == 1

    finding = findings[0]

    assert finding.title == "Conflito de identidade | mac_address"
    assert "Valor observado: AA:BB:CC:DD:EE:FF" in finding.description
    assert "Valor de referência: 00:11:22:33:44:55" in finding.description


def test_creates_independent_findings_for_hostname_and_mac(
    db_session,
    reconciliation_context,
):
    assessment = create_assessment(
        db_session,
        reconciliation_context,
        ["hostname", "mac_address"],
    )

    findings = process_reconciliation_assessment(
        db_session,
        assessment,
    )

    assert len(findings) == 2
    assert {finding.title for finding in findings} == {
        "Conflito de identidade | hostname",
        "Conflito de identidade | mac_address",
    }

    assert all(assessment in finding.assessments for finding in findings)


def test_does_not_create_finding_for_only_ip_divergence(
    db_session,
    reconciliation_context,
):
    assessment = create_assessment(
        db_session,
        reconciliation_context,
        ["ip_address"],
    )

    findings = process_reconciliation_assessment(
        db_session,
        assessment,
    )

    assert findings == []
    assert db_session.scalar(select(Finding)) is None


@pytest.mark.parametrize(
    "divergent_attributes",
    [
        [],
        ["hostname"],
        ["mac_address"],
    ],
)
def test_does_not_create_finding_when_attribute_values_are_missing(
    db_session,
    reconciliation_context,
    divergent_attributes,
):
    observed_values = {
        "hostname": None,
        "mac_address": None,
    }

    assessment = create_assessment(
        db_session,
        reconciliation_context,
        divergent_attributes,
        observed_values=observed_values,
    )

    findings = process_reconciliation_assessment(
        db_session,
        assessment,
    )

    assert findings == []


@pytest.mark.parametrize(
    "attribute, observed_value",
    [
        ("hostname", "server-02"),
        ("mac_address", "AA:BB:CC:DD:EE:FF"),
    ],
)
def test_does_not_create_finding_when_reference_value_is_missing(
    db_session,
    reconciliation_context,
    attribute,
    observed_value,
):
    reference_observation = reconciliation_context[
        "reference_observation"
    ]
    setattr(reference_observation, attribute, None)

    assessment = create_assessment(
        db_session,
        reconciliation_context,
        [attribute],
        observed_values={attribute: observed_value},
    )

    findings = process_reconciliation_assessment(
        db_session,
        assessment,
    )

    assert findings == []


def test_does_not_create_finding_without_candidate_observation(
    db_session,
    reconciliation_context,
):
    assessment = create_assessment(
        db_session,
        reconciliation_context,
        ["hostname"],
    )
    assessment.candidate_observation = None
    db_session.flush()

    findings = process_reconciliation_assessment(
        db_session,
        assessment,
    )

    assert findings == []


def test_updates_open_finding_and_preserves_previous_evidence(
    db_session,
    reconciliation_context,
):
    first_detected_at = datetime(2026, 12, 20, tzinfo=timezone.utc)
    last_detected_at = datetime(2026, 12, 27, tzinfo=timezone.utc)

    first_assessment = create_assessment(
        db_session,
        reconciliation_context,
        ["hostname"],
        evaluated_at=first_detected_at,
    )

    first_findings = process_reconciliation_assessment(
        db_session,
        first_assessment,
    )
    db_session.flush()

    finding = first_findings[0]
    original_first_detected_at = finding.first_detected_at

    second_assessment = create_assessment(
        db_session,
        reconciliation_context,
        ["hostname"],
        observed_values={"hostname": "server-03"},
        evaluated_at=last_detected_at,
    )

    second_findings = process_reconciliation_assessment(
        db_session,
        second_assessment,
    )
    db_session.flush()

    assert len(second_findings) == 1
    assert second_findings[0].id == finding.id
    assert finding.first_detected_at == original_first_detected_at
    assert finding.last_detected_at == last_detected_at
    assert "Valor observado: server-03" in finding.description
    assert first_assessment in finding.assessments
    assert second_assessment in finding.assessments
    assert first_assessment.observation in finding.observations
    assert second_assessment.observation in finding.observations

    assert len(finding.assessments) == 2
    assert len(finding.observations) == 2


@pytest.mark.parametrize(
    ("status", "timestamp_field"),
    [
        (FindingStatus.RESOLVED, "resolved_at"),
        (FindingStatus.DISMISSED, "dismissed_at"),
    ],
)
def test_creates_new_finding_when_previous_one_is_closed(
    db_session,
    reconciliation_context,
    status,
    timestamp_field,
):
    assessment = create_assessment(
        db_session,
        reconciliation_context,
        ["hostname"],
    )

    first_findings = process_reconciliation_assessment(
        db_session,
        assessment,
    )
    db_session.flush()

    previous_finding = first_findings[0]
    previous_finding.status = status
    setattr(
        previous_finding,
        timestamp_field,
        datetime.now(timezone.utc),
    )
    db_session.flush()

    new_assessment = create_assessment(
        db_session,
        reconciliation_context,
        ["hostname"],
        observed_values={"hostname": "server-03"},
    )

    new_findings = process_reconciliation_assessment(
        db_session,
        new_assessment,
    )
    db_session.flush()

    assert len(new_findings) == 1

    new_finding = new_findings[0]

    assert new_finding.id != previous_finding.id
    assert new_finding.status == FindingStatus.OPEN
    assert new_finding.identity_key == previous_finding.identity_key
    assert previous_finding.status == status


def test_does_not_duplicate_associations_when_processing_same_assessment(
    db_session,
    reconciliation_context,
):
    assessment = create_assessment(
        db_session,
        reconciliation_context,
        ["hostname"],
    )

    first_result = process_reconciliation_assessment(
        db_session,
        assessment,
    )
    second_result = process_reconciliation_assessment(
        db_session,
        assessment,
    )
    db_session.flush()

    assert len(first_result) == 1
    assert len(second_result) == 1
    assert first_result[0].id == second_result[0].id
    assert len(first_result[0].assessments) == 1
    assert len(first_result[0].observations) == 1


def test_assessment_with_hostname_and_ip_divergence_links_only_hostname(
    db_session,
    reconciliation_context,
):
    assessment = create_assessment(
        db_session,
        reconciliation_context,
        ["hostname", "ip_address"],
    )

    findings = process_reconciliation_assessment(
        db_session,
        assessment,
    )
    db_session.flush()

    assert len(findings) == 1
    assert findings[0].title == "Conflito de identidade | hostname"
    assert assessment in findings[0].assessments


def test_creates_independent_findings_for_different_attributes(
    db_session,
    reconciliation_context,
):
    hostname_assessment = create_assessment(
        db_session,
        reconciliation_context,
        ["hostname"],
    )
    mac_assessment = create_assessment(
        db_session,
        reconciliation_context,
        ["mac_address"],
    )

    hostname_findings = process_reconciliation_assessment(
        db_session,
        hostname_assessment,
    )
    mac_findings = process_reconciliation_assessment(
        db_session,
        mac_assessment,
    )

    assert len(hostname_findings) == 1
    assert len(mac_findings) == 1
    assert hostname_findings[0].id != mac_findings[0].id
    assert hostname_findings[0].identity_key != mac_findings[0].identity_key

def test_creates_initial_open_status_history(
    db_session,
    reconciliation_context,
):
    assessment = create_assessment(
        db_session,
        reconciliation_context,
        ["hostname"],
    )

    findings = process_reconciliation_assessment(
        db_session,
        assessment,
    )
    db_session.flush()

    finding = findings[0]

    assert len(finding.status_history) == 1

    history = finding.status_history[0]

    assert history.finding_id == finding.id
    assert history.previous_status is None
    assert history.new_status == FindingStatus.OPEN
    assert history.changed_at == finding.created_at
    assert history.reason is None


def test_does_not_duplicate_initial_history_when_finding_is_updated(
    db_session,
    reconciliation_context,
):
    first_assessment = create_assessment(
        db_session,
        reconciliation_context,
        ["hostname"],
    )

    findings = process_reconciliation_assessment(
        db_session,
        first_assessment,
    )
    db_session.flush()

    finding = findings[0]

    second_assessment = create_assessment(
        db_session,
        reconciliation_context,
        ["hostname"],
        observed_values={"hostname": "server-03"},
    )

    process_reconciliation_assessment(
        db_session,
        second_assessment,
    )
    db_session.flush()

    assert len(finding.status_history) == 1
    assert finding.status_history[0].new_status == FindingStatus.OPEN


def test_links_recurrences_to_the_immediately_previous_finding(
    db_session,
    reconciliation_context,
):
    first_assessment = create_assessment(
        db_session,
        reconciliation_context,
        ["hostname"],
    )
    first_findings = process_reconciliation_assessment(
        db_session,
        first_assessment,
    )
    db_session.flush()

    first_finding = first_findings[0]

    assert first_finding.recurrence_of_id is None

    first_finding.status = FindingStatus.RESOLVED
    first_finding.resolved_at = datetime.now(timezone.utc)
    db_session.flush()

    second_assessment = create_assessment(
        db_session,
        reconciliation_context,
        ["hostname"],
        observed_values={"hostname": "server-03"},
    )
    second_findings = process_reconciliation_assessment(
        db_session,
        second_assessment,
    )
    db_session.flush()

    second_finding = second_findings[0]

    assert second_finding.recurrence_of_id == first_finding.id
    assert second_finding.identity_key == first_finding.identity_key

    second_finding.status = FindingStatus.RESOLVED
    second_finding.resolved_at = datetime.now(timezone.utc)
    db_session.flush()

    third_assessment = create_assessment(
        db_session,
        reconciliation_context,
        ["hostname"],
        observed_values={"hostname": "server-04"},
    )
    third_findings = process_reconciliation_assessment(
        db_session,
        third_assessment,
    )
    db_session.flush()

    third_finding = third_findings[0]

    assert third_finding.recurrence_of_id == second_finding.id
    assert third_finding.recurrence_of_id != first_finding.id
    assert third_finding.identity_key == first_finding.identity_key