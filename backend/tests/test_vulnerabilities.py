import uuid
from datetime import datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import engine
from app.models import (
    AssetObservation,
    DataSource,
    DataSourceType,
    ScanExecution,
    ScanExecutionStatus,
    Vulnerability,
    VulnerabilityOccurrence,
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
def vulnerability_records(db_session):
    data_source = DataSource(
        name=f"Scanner de teste {uuid.uuid4().hex[:8]}",
        source_type=DataSourceType.VULNERABILITY_SCANNER,
    )

    observations = [
        AssetObservation(
            data_source=data_source,
            raw_data={"hostname": f"host-{index}"},
        )
        for index in range(2)
    ]

    scan_executions = [
        ScanExecution(
            data_source=data_source,
            started_at=datetime.now(timezone.utc),
            status=ScanExecutionStatus.COMPLETED,
            scope={"targets": [f"192.168.1.{index + 10}"]},
        )
        for index in range(2)
    ]

    db_session.add_all([
        data_source,
        *observations,
        *scan_executions,
    ])
    db_session.flush()

    return observations, scan_executions


def create_vulnerability(cve_id="CVE-2026-12345", **kwargs):
    values = {
        "description": "Vulnerabilidade utilizada nos testes.",
        "cvss_version": "3.1",
        "cvss_score": Decimal("7.5"),
        "severity": "HIGH",
        "source": "NVD",
    }
    values.update(kwargs)

    return Vulnerability(
        cve_id=cve_id,
        **values,
    )


def test_creates_vulnerability(db_session):
    vulnerability = create_vulnerability()

    db_session.add(vulnerability)
    db_session.flush()

    assert vulnerability.id is not None
    assert vulnerability.cve_id == "CVE-2026-12345"
    assert vulnerability.cvss_score == Decimal("7.5")
    assert vulnerability.source == "NVD"


def test_allows_multiple_vulnerabilities_without_cve(db_session):
    vulnerabilities = [
        create_vulnerability(cve_id=None),
        create_vulnerability(cve_id=None),
    ]

    db_session.add_all(vulnerabilities)
    db_session.flush()

    assert vulnerabilities[0].id is not None
    assert vulnerabilities[1].id is not None
    assert vulnerabilities[0].id != vulnerabilities[1].id


def test_prevents_duplicate_cve_id(db_session):
    db_session.add(create_vulnerability())
    db_session.flush()

    duplicate = create_vulnerability()

    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(duplicate)
            db_session.flush()


@pytest.mark.parametrize(
    "score",
    [
        Decimal("-0.1"),
        Decimal("10.1"),
    ],
)
def test_rejects_cvss_score_outside_valid_range(db_session, score):
    vulnerability = create_vulnerability(cvss_score=score)

    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(vulnerability)
            db_session.flush()


def test_allows_vulnerability_without_cvss_score(db_session):
    vulnerability = create_vulnerability(cvss_score=None)

    db_session.add(vulnerability)
    db_session.flush()

    assert vulnerability.id is not None
    assert vulnerability.cvss_score is None


def test_creates_occurrence_linked_to_observation_and_scan(
    db_session,
    vulnerability_records,
):
    observations, scan_executions = vulnerability_records
    vulnerability = create_vulnerability()

    occurrence = VulnerabilityOccurrence(
        vulnerability=vulnerability,
        asset_observation=observations[0],
        scan_execution=scan_executions[0],
        detected_at=datetime.now(timezone.utc),
    )

    db_session.add(occurrence)
    db_session.flush()

    assert occurrence.id is not None
    assert occurrence.vulnerability_id == vulnerability.id
    assert occurrence.asset_observation_id == observations[0].id
    assert occurrence.scan_execution_id == scan_executions[0].id


def test_allows_occurrence_without_scan_execution(
    db_session,
    vulnerability_records,
):
    observations, _ = vulnerability_records
    vulnerability = create_vulnerability()

    occurrence = VulnerabilityOccurrence(
        vulnerability=vulnerability,
        asset_observation=observations[0],
    )

    db_session.add(occurrence)
    db_session.flush()

    assert occurrence.id is not None
    assert occurrence.scan_execution_id is None


def test_preserves_occurrences_from_different_scans(
    db_session,
    vulnerability_records,
):
    observations, scan_executions = vulnerability_records
    vulnerability = create_vulnerability()

    occurrences = [
        VulnerabilityOccurrence(
            vulnerability=vulnerability,
            asset_observation=observations[0],
            scan_execution=scan_executions[0],
        ),
        VulnerabilityOccurrence(
            vulnerability=vulnerability,
            asset_observation=observations[1],
            scan_execution=scan_executions[1],
        ),
    ]

    db_session.add_all(occurrences)
    db_session.flush()

    saved_occurrences = db_session.scalars(
        select(VulnerabilityOccurrence).where(
            VulnerabilityOccurrence.vulnerability_id == vulnerability.id,
        )
    ).all()

    assert len(saved_occurrences) == 2
    assert {
        occurrence.scan_execution_id
        for occurrence in saved_occurrences
    } == {
        scan_executions[0].id,
        scan_executions[1].id,
    }