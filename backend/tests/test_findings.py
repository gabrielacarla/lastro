import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import engine
from app.models import (
    Asset,
    AssetObservation,
    DataSource,
    DataSourceType,
    Finding,
    FindingStatus,
    FindingType,
    ReconciliationAssessment,
    ReconciliationClassification,
    finding_assessments,
    finding_observations,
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
def finding_records(db_session):
    data_source = DataSource(
        name=f"Fonte de teste {uuid.uuid4().hex[:8]}",
        source_type=DataSourceType.INVENTORY,
    )

    observations = [
        AssetObservation(
            data_source=data_source,
            raw_data={"hostname": f"host-{index}"},
        )
        for index in range(2)
    ]

    db_session.add_all([data_source, *observations])
    db_session.flush()

    return observations


@pytest.fixture
def assessment_records(db_session, finding_records):
    asset = Asset()
    db_session.add(asset)
    db_session.flush()

    assessments = [
        ReconciliationAssessment(
            observation=observation,
            candidate_asset=asset,
            classification=ReconciliationClassification.CONFIRMED,
            reasons={
                "matching_attributes": [
                    {"attribute": "hostname"},
                ],
                "divergent_attributes": [
                    {"attribute": "mac_address"},
                ],
                "unavailable_attributes": [],
            },
        )
        for observation in finding_records
    ]

    db_session.add_all(assessments)
    db_session.flush()

    return asset, assessments


def create_finding(identity_key="a" * 64, **kwargs):
    return Finding(
        finding_type=FindingType.ASSET_IDENTITY_CONFLICT,
        identity_key=identity_key,
        title="Conflito de identidade",
        description="Foram encontradas informações divergentes.",
        **kwargs,
    )


def test_creates_open_finding(db_session):
    finding = create_finding()

    db_session.add(finding)
    db_session.flush()

    assert finding.id is not None
    assert finding.status == FindingStatus.OPEN
    assert finding.resolved_at is None
    assert finding.dismissed_at is None


def test_prevents_duplicate_open_findings(db_session):
    db_session.add(create_finding())
    db_session.flush()

    duplicate = create_finding()

    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(duplicate)
            db_session.flush()


@pytest.mark.parametrize(
    ("status", "timestamp_field"),
    [
        (FindingStatus.RESOLVED, "resolved_at"),
        (FindingStatus.DISMISSED, "dismissed_at"),
    ],
)
def test_allows_new_finding_after_previous_one_is_closed(
    db_session,
    status,
    timestamp_field,
):
    previous = create_finding()
    db_session.add(previous)
    db_session.flush()

    previous.status = status
    setattr(previous, timestamp_field, datetime.now(timezone.utc))
    db_session.flush()

    new_finding = create_finding()
    db_session.add(new_finding)
    db_session.flush()

    assert new_finding.id is not None
    assert new_finding.identity_key == previous.identity_key


def test_links_multiple_observations_to_finding(
    db_session,
    finding_records,
):
    finding = create_finding()
    finding.observations.extend(finding_records)

    db_session.add(finding)
    db_session.flush()

    total = db_session.scalar(
        select(func.count()).select_from(finding_observations).where(
            finding_observations.c.finding_id == finding.id,
        )
    )

    assert total == 2


def test_prevents_duplicate_observation_link(
    db_session,
    finding_records,
):
    finding = create_finding()
    finding.observations.append(finding_records[0])

    db_session.add(finding)
    db_session.flush()

    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            finding.observations.append(finding_records[0])
            db_session.flush()


def test_prevents_finding_from_referencing_itself(db_session):
    finding = create_finding()
    db_session.add(finding)
    db_session.flush()

    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            finding.recurrence_of_id = finding.id
            db_session.flush()


def test_links_multiple_assessments_to_finding(
    db_session,
    assessment_records,
):
    _, assessments = assessment_records
    finding = create_finding()

    finding.assessments.extend(assessments)

    db_session.add(finding)
    db_session.flush()

    total = db_session.scalar(
        select(func.count()).select_from(finding_assessments).where(
            finding_assessments.c.finding_id == finding.id,
        )
    )

    assert total == 2
    assert set(finding.assessments) == set(assessments)


def test_links_multiple_findings_to_assessment(
    db_session,
    assessment_records,
):
    _, assessments = assessment_records
    assessment = assessments[0]

    findings = [
        create_finding(identity_key="b" * 64),
        create_finding(identity_key="c" * 64),
    ]

    assessment.findings.extend(findings)

    db_session.add_all(findings)
    db_session.flush()

    total = db_session.scalar(
        select(func.count()).select_from(finding_assessments).where(
            finding_assessments.c.assessment_id == assessment.id,
        )
    )

    assert total == 2
    assert set(assessment.findings) == set(findings)


def test_assessment_relationship_is_available_from_both_sides(
    db_session,
    assessment_records,
):
    _, assessments = assessment_records
    finding = create_finding()

    finding.assessments.append(assessments[0])

    db_session.add(finding)
    db_session.flush()
    db_session.expire_all()

    persisted_finding = db_session.get(Finding, finding.id)
    persisted_assessment = db_session.get(
        ReconciliationAssessment,
        assessments[0].id,
    )

    assert persisted_assessment in persisted_finding.assessments
    assert persisted_finding in persisted_assessment.findings


def test_prevents_duplicate_assessment_link(
    db_session,
    assessment_records,
):
    _, assessments = assessment_records
    finding = create_finding()

    finding.assessments.append(assessments[0])

    db_session.add(finding)
    db_session.flush()

    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            finding.assessments.append(assessments[0])
            db_session.flush()