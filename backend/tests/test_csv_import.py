import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import func, select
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
    ImportBatch,
    ImportBatchStatus,
    ReconciliationAssessment,
    ReconciliationClassification,
    ReconciliationDecision,
    ReconciliationDecisionStatus,
    ScanExecution,
    ScanExecutionStatus,
)
from app.services.csv_import import (
    MAX_FILE_SIZE,
    CSVImportError,
    import_csv,
    normalize_row,
    parse_csv,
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
def inventory_source(db_session):
    source = DataSource(
        name=f"Inventário de teste {uuid.uuid4().hex[:8]}",
        source_type=DataSourceType.INVENTORY,
    )

    db_session.add(source)
    db_session.flush()

    return source


@pytest.fixture
def scan_execution(db_session, inventory_source):
    scan = ScanExecution(
        data_source_id=inventory_source.id,
        started_at=datetime.now(timezone.utc),
        status=ScanExecutionStatus.COMPLETED,
        scope={"targets": ["192.168.1.0/24"]},
    )

    db_session.add(scan)
    db_session.flush()

    return scan


@pytest.fixture
def confirmed_candidate(db_session, inventory_source):
    asset = Asset()
    observation = AssetObservation(
        data_source=inventory_source,
        raw_data={},
        hostname="server-01",
        ip_address="192.168.1.10",
        mac_address="00:11:22:33:44:55",
        operating_system="Linux",
    )

    db_session.add_all([asset, observation])
    db_session.flush()

    decision = ReconciliationDecision(
        asset=asset,
        observation=observation,
        status=ReconciliationDecisionStatus.CONFIRMED,
    )

    db_session.add(decision)
    db_session.flush()

    return asset, observation

def csv_content(*rows):
    header = (
        "source_record_id,hostname,ip_address,mac_address,"
        "operating_system,observed_at"
    )

    return ("\n".join([header, *rows])).encode("utf-8")


def test_parses_csv_with_bom():
    content = (
        "\ufeffsource_record_id,hostname,ip_address,mac_address,"
        "operating_system,observed_at\n"
        "record-1,server-01,192.168.1.10,00:11:22:33:44:55,"
        "Linux,2026-12-08T10:00:00Z"
    ).encode("utf-8")

    rows = parse_csv(content)

    assert len(rows) == 1
    assert rows[0]["source_record_id"] == "record-1"
    assert rows[0]["hostname"] == "server-01"


def test_rejects_csv_without_required_columns():
    content = b"hostname,ip_address\nserver-01,192.168.1.10"

    with pytest.raises(CSVImportError, match="Colunas ausentes"):
        parse_csv(content)


def test_rejects_csv_with_duplicate_columns():
    content = (
        b"source_record_id,hostname,hostname,ip_address,"
        b"mac_address,operating_system,observed_at"
    )

    with pytest.raises(CSVImportError, match="colunas duplicados"):
        parse_csv(content)


def test_rejects_file_larger_than_limit():
    content = b"x" * (MAX_FILE_SIZE + 1)

    with pytest.raises(CSVImportError, match="10 MB"):
        parse_csv(content)


def test_normalizes_observation_values():
    row = {
        "source_record_id": " record-1 ",
        "hostname": " SERVER-01 ",
        "ip_address": "192.168.001.010",
        "mac_address": "00-11-22-33-44-55",
        "operating_system": " Linux ",
        "observed_at": "2026-12-08T13:00:00+03:00",
    }

    with pytest.raises(ValueError, match="Endereço IP inválido"):
        normalize_row(row)


def test_normalizes_valid_ip_mac_hostname_and_timestamp():
    row = {
        "source_record_id": " record-1 ",
        "hostname": " SERVER-01 ",
        "ip_address": "192.168.1.10",
        "mac_address": "00-11-22-33-44-55",
        "operating_system": " Linux ",
        "observed_at": "2026-12-08T13:00:00+03:00",
    }

    normalized = normalize_row(row)

    assert normalized["source_record_id"] == "record-1"
    assert normalized["hostname"] == "server-01"
    assert str(normalized["ip_address"]) == "192.168.1.10"
    assert normalized["mac_address"] == "00:11:22:33:44:55"
    assert normalized["operating_system"] == "Linux"
    assert normalized["observed_at"] == datetime(
        2026, 12, 8, 10, 0, tzinfo=timezone.utc
    )


def test_rejects_timestamp_without_timezone():
    row = {
        "source_record_id": "record-1",
        "hostname": "server-01",
        "ip_address": "",
        "mac_address": "",
        "operating_system": "Linux",
        "observed_at": "2026-12-08T10:00:00",
    }

    with pytest.raises(ValueError, match="fuso horário"):
        normalize_row(row)


def test_imports_observations_and_preserves_original_data(
    db_session,
    inventory_source,
):
    content = csv_content(
        "record-1,SERVER-01,192.168.1.10,00-11-22-33-44-55,"
        "Linux,2026-12-08T10:00:00Z"
    )

    batch, duplicate = import_csv(
        db_session,
        data_source_id=inventory_source.id,
        filename="inventario.csv",
        content=content,
    )

    observation = db_session.scalar(
        select(AssetObservation).where(
            AssetObservation.import_batch_id == batch.id
        )
    )

    assert duplicate is False
    assert batch.status == ImportBatchStatus.COMPLETED
    assert batch.total_records == 1
    assert batch.processed_records == 1
    assert batch.error_details is None
    assert observation is not None
    assert observation.hostname == "server-01"
    assert observation.mac_address == "00:11:22:33:44:55"
    assert observation.raw_data["hostname"] == "SERVER-01"
    assert observation.raw_data["mac_address"] == "00-11-22-33-44-55"


def test_keeps_valid_rows_when_another_row_is_invalid(
    db_session,
    inventory_source,
):
    content = csv_content(
        "record-1,server-01,192.168.1.10,00:11:22:33:44:55,"
        "Linux,2026-12-08T10:00:00Z",
        "record-2,server-02,ip-invalido,00:11:22:33:44:66,"
        "Windows,2026-12-08T10:00:00Z",
    )

    batch, duplicate = import_csv(
        db_session,
        data_source_id=inventory_source.id,
        filename="inventario.csv",
        content=content,
    )

    assert duplicate is False
    assert batch.status == ImportBatchStatus.COMPLETED_WITH_ERRORS
    assert batch.total_records == 2
    assert batch.processed_records == 1
    assert batch.error_details["rows"][0]["line"] == 3
    assert "Endereço IP inválido" in (
        batch.error_details["rows"][0]["message"]
    )


def test_marks_batch_as_failed_when_all_rows_are_invalid(
    db_session,
    inventory_source,
):
    content = csv_content(
        "record-1,server-01,ip-invalido,00:11:22:33:44:55,"
        "Linux,2026-12-08T10:00:00Z"
    )

    batch, _ = import_csv(
        db_session,
        data_source_id=inventory_source.id,
        filename="inventario.csv",
        content=content,
    )

    assert batch.status == ImportBatchStatus.FAILED
    assert batch.total_records == 1
    assert batch.processed_records == 0
    assert len(batch.error_details["rows"]) == 1


def test_rejects_duplicate_source_record_id_in_same_file(
    db_session,
    inventory_source,
):
    content = csv_content(
        "record-1,server-01,192.168.1.10,00:11:22:33:44:55,"
        "Linux,2026-12-08T10:00:00Z",
        "record-1,server-02,192.168.1.11,00:11:22:33:44:66,"
        "Windows,2026-12-08T11:00:00Z",
    )

    batch, _ = import_csv(
        db_session,
        data_source_id=inventory_source.id,
        filename="inventario.csv",
        content=content,
    )

    assert batch.total_records == 2
    assert batch.processed_records == 1
    assert batch.status == ImportBatchStatus.COMPLETED_WITH_ERRORS
    assert "Identificador de origem repetido" in (
        batch.error_details["rows"][0]["message"]
    )


def test_returns_existing_batch_when_file_is_reimported(
    db_session,
    inventory_source,
):
    content = csv_content(
        "record-1,server-01,192.168.1.10,00:11:22:33:44:55,"
        "Linux,2026-12-08T10:00:00Z"
    )

    first_batch, first_duplicate = import_csv(
        db_session,
        data_source_id=inventory_source.id,
        filename="inventario.csv",
        content=content,
    )

    second_batch, second_duplicate = import_csv(
        db_session,
        data_source_id=inventory_source.id,
        filename="outro-nome.csv",
        content=content,
    )

    total_observations = db_session.scalar(
        select(func.count(AssetObservation.id)).where(
            AssetObservation.data_source_id == inventory_source.id
        )
    )

    assert first_duplicate is False
    assert second_duplicate is True
    assert second_batch.id == first_batch.id
    assert total_observations == 1


def test_allows_same_file_as_a_new_collection(
    db_session,
    inventory_source,
):
    content = csv_content(
        "record-1,server-01,192.168.1.10,00:11:22:33:44:55,"
        "Linux,2026-12-08T10:00:00Z"
    )

    first_batch, _ = import_csv(
        db_session,
        data_source_id=inventory_source.id,
        filename="inventario.csv",
        content=content,
    )

    second_batch, duplicate = import_csv(
        db_session,
        data_source_id=inventory_source.id,
        filename="inventario.csv",
        content=content,
        new_collection=True,
    )

    total_observations = db_session.scalar(
        select(func.count(AssetObservation.id)).where(
            AssetObservation.data_source_id == inventory_source.id
        )
    )

    assert duplicate is False
    assert second_batch.id != first_batch.id
    assert total_observations == 2


def test_same_file_in_same_scan_is_always_duplicate(
    db_session,
    inventory_source,
    scan_execution,
):
    content = csv_content(
        "record-1,server-01,192.168.1.10,00:11:22:33:44:55,"
        "Linux,2026-12-08T10:00:00Z"
    )

    first_batch, _ = import_csv(
        db_session,
        data_source_id=inventory_source.id,
        filename="inventario.csv",
        content=content,
        scan_execution_id=scan_execution.id,
    )

    second_batch, duplicate = import_csv(
        db_session,
        data_source_id=inventory_source.id,
        filename="inventario.csv",
        content=content,
        scan_execution_id=scan_execution.id,
        new_collection=True,
    )

    assert duplicate is True
    assert second_batch.id == first_batch.id


def test_allows_same_file_in_different_scans(
    db_session,
    inventory_source,
):
    first_scan = ScanExecution(
        data_source_id=inventory_source.id,
        started_at=datetime.now(timezone.utc),
        status=ScanExecutionStatus.COMPLETED,
        scope={"targets": ["192.168.1.0/24"]},
    )
    second_scan = ScanExecution(
        data_source_id=inventory_source.id,
        started_at=datetime.now(timezone.utc),
        status=ScanExecutionStatus.COMPLETED,
        scope={"targets": ["192.168.2.0/24"]},
    )

    db_session.add_all([first_scan, second_scan])
    db_session.flush()

    content = csv_content(
        "record-1,server-01,192.168.1.10,00:11:22:33:44:55,"
        "Linux,2026-12-08T10:00:00Z"
    )

    first_batch, _ = import_csv(
        db_session,
        data_source_id=inventory_source.id,
        filename="inventario.csv",
        content=content,
        scan_execution_id=first_scan.id,
    )

    second_batch, duplicate = import_csv(
        db_session,
        data_source_id=inventory_source.id,
        filename="inventario.csv",
        content=content,
        scan_execution_id=second_scan.id,
    )

    assert duplicate is False
    assert first_batch.id != second_batch.id


def test_rejects_csv_without_records(
    db_session,
    inventory_source,
):
    content = (
        "source_record_id,hostname,ip_address,mac_address,"
        "operating_system,observed_at"
    ).encode("utf-8")

    with pytest.raises(CSVImportError, match="não contém registros"):
        import_csv(
            db_session,
            data_source_id=inventory_source.id,
            filename="vazio.csv",
            content=content,
        )

def test_generates_assessment_with_candidate_observation_provenance(
    db_session,
    inventory_source,
    confirmed_candidate,
):
    candidate_asset, candidate_observation = confirmed_candidate
    content = csv_content(
        "record-2,server-01,192.168.1.20,00:11:22:33:44:55,"
        "Linux,2026-12-08T11:00:00Z"
    )

    batch, duplicate = import_csv(
        db_session,
        data_source_id=inventory_source.id,
        filename="discovery.csv",
        content=content,
    )

    imported_observation = db_session.scalar(
        select(AssetObservation).where(
            AssetObservation.import_batch_id == batch.id
        )
    )
    assessment = db_session.scalar(
        select(ReconciliationAssessment).where(
            ReconciliationAssessment.observation_id
            == imported_observation.id
        )
    )

    assert duplicate is False
    assert imported_observation is not None
    assert assessment is not None
    assert assessment.candidate_asset_id == candidate_asset.id
    assert assessment.candidate_observation_id == candidate_observation.id
    assert (
        assessment.classification
        == ReconciliationClassification.CONFIRMED
    )
    assert assessment.reasons["divergent_attributes"] == [
        {
            "attribute": "ip_address",
            "description": "Endereço IP divergente entre as observações.",
        }
    ]

    total_findings = db_session.scalar(
        select(func.count(Finding.id))
    )

    assert total_findings == 0


def test_does_not_generate_duplicate_assessments_when_file_is_reimported(
    db_session,
    inventory_source,
    confirmed_candidate,
):
    content = csv_content(
        "record-2,server-02,192.168.1.20,00:11:22:33:44:55,"
        "Linux,2026-12-08T11:00:00Z"
    )

    first_batch, first_duplicate = import_csv(
        db_session,
        data_source_id=inventory_source.id,
        filename="discovery.csv",
        content=content,
    )
    second_batch, second_duplicate = import_csv(
        db_session,
        data_source_id=inventory_source.id,
        filename="outro-nome.csv",
        content=content,
    )

    total_assessments = db_session.scalar(
        select(func.count(ReconciliationAssessment.id))
    )

    assert first_duplicate is False
    assert second_duplicate is True
    total_findings = db_session.scalar(
        select(func.count(Finding.id))
    )

    assert second_batch.id == first_batch.id
    assert total_assessments == 1
    assert total_findings == 1


def test_does_not_generate_assessments_without_confirmed_candidates(
    db_session,
    inventory_source,
):
    content = csv_content(
        "record-1,server-01,192.168.1.10,00:11:22:33:44:55,"
        "Linux,2026-12-08T10:00:00Z"
    )

    batch, duplicate = import_csv(
        db_session,
        data_source_id=inventory_source.id,
        filename="inventario.csv",
        content=content,
    )

    total_assets = db_session.scalar(
        select(func.count(Asset.id))
    )
    total_assessments = db_session.scalar(
        select(func.count(ReconciliationAssessment.id))
    )

    assert duplicate is False
    assert batch.processed_records == 1
    assert total_assets == 0
    assert total_assessments == 0


def test_creates_finding_for_divergent_hostname_during_import(
    db_session,
    inventory_source,
    confirmed_candidate,
):
    candidate_asset, candidate_observation = confirmed_candidate

    content = csv_content(
        "record-2,server-02,192.168.1.20,00:11:22:33:44:55,"
        "Linux,2026-12-08T11:00:00Z"
    )

    batch, duplicate = import_csv(
        db_session,
        data_source_id=inventory_source.id,
        filename="discovery.csv",
        content=content,
    )

    imported_observation = db_session.scalar(
        select(AssetObservation).where(
            AssetObservation.import_batch_id == batch.id
        )
    )

    assessment = db_session.scalar(
        select(ReconciliationAssessment).where(
            ReconciliationAssessment.observation_id
            == imported_observation.id
        )
    )

    finding = db_session.scalar(
        select(Finding).where(
            Finding.finding_type
            == FindingType.ASSET_IDENTITY_CONFLICT
        )
    )

    assert duplicate is False
    assert imported_observation is not None
    assert assessment is not None
    assert assessment.candidate_asset_id == candidate_asset.id
    assert finding is not None
    assert finding.status == FindingStatus.OPEN
    assert finding.title == "Conflito de identidade | hostname"
    assert "Valor observado: server-02" in finding.description
    assert "Valor de referência: server-01" in finding.description
    assert assessment in finding.assessments
    assert imported_observation in finding.observations
    assert candidate_observation not in finding.observations