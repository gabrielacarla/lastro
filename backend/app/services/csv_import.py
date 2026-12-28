import csv
import hashlib
import io
import ipaddress
import json
import re
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    AssetObservation,
    ImportBatch,
    ImportBatchStatus,
    ReconciliationAssessment,
)
from app.services.finding_lifecycle import (
    process_reconciliation_assessment,
)
from app.services.reconciliation import (
    compare_observations,
    find_candidate_observations,
)


CSV_COLUMNS = {
    "source_record_id",
    "hostname",
    "ip_address",
    "mac_address",
    "operating_system",
    "observed_at",
}

IDENTITY_FIELDS = {
    "source_record_id",
    "hostname",
    "ip_address",
    "mac_address",
}

MAC_PATTERN = re.compile(
    r"^[0-9a-fA-F]{2}([-:])[0-9a-fA-F]{2}"
    r"(?:\1[0-9a-fA-F]{2}){4}$"
)

MAX_FILE_SIZE = 10 * 1024 * 1024


class CSVImportError(ValueError):
    pass


def calculate_file_hash(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def normalize_value(value: str | None) -> str | None:
    if value is None:
        return None

    value = value.strip()
    return value or None


def normalize_mac(value: str | None) -> str | None:
    value = normalize_value(value)

    if value is None:
        return None

    if not MAC_PATTERN.fullmatch(value):
        raise ValueError("Endereço MAC inválido.")

    return value.replace("-", ":").lower()


def normalize_ip(value: str | None):
    value = normalize_value(value)

    if value is None:
        return None

    try:
        return ipaddress.ip_address(value)
    except ValueError as exc:
        raise ValueError("Endereço IP inválido.") from exc


def normalize_timestamp(value: str | None) -> datetime | None:
    value = normalize_value(value)

    if value is None:
        return None

    try:
        timestamp = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
    except ValueError as exc:
        raise ValueError("Data e hora em formato inválido.") from exc

    if timestamp.tzinfo is None:
        raise ValueError("A data e hora precisam informar o fuso horário.")

    return timestamp.astimezone(timezone.utc)


def normalize_row(
    row: dict[str, str | None],
) -> dict[str, Any]:
    normalized = {
        "source_record_id": normalize_value(row.get("source_record_id")),
        "hostname": normalize_value(row.get("hostname")),
        "ip_address": normalize_ip(row.get("ip_address")),
        "mac_address": normalize_mac(row.get("mac_address")),
        "operating_system": normalize_value(row.get("operating_system")),
        "observed_at": normalize_timestamp(row.get("observed_at")),
    }

    if normalized["hostname"]:
        normalized["hostname"] = normalized["hostname"].lower()

        if len(normalized["hostname"]) > 253:
            raise ValueError("Hostname excede o limite de 253 caracteres.")

    if normalized["source_record_id"]:
        if len(normalized["source_record_id"]) > 255:
            raise ValueError("Identificador de origem excede 255 caracteres.")

    if normalized["operating_system"]:
        if len(normalized["operating_system"]) > 255:
            raise ValueError("Sistema operacional excede 255 caracteres.")

    if not any(normalized[field] for field in IDENTITY_FIELDS):
        raise ValueError(
            "Informe ao menos um identificador: "
            "source_record_id, hostname, ip_address ou mac_address."
        )

    return normalized


def create_fingerprint(normalized: dict[str, Any]) -> str:
    values = {}

    for key, value in normalized.items():
        if isinstance(value, datetime):
            values[key] = value.isoformat()
        elif value is not None:
            values[key] = str(value)
        else:
            values[key] = None

    content = json.dumps(
        values,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")

    return hashlib.sha256(content).hexdigest()


def parse_csv(content: bytes) -> list[dict[str, str | None]]:
    if len(content) > MAX_FILE_SIZE:
        raise CSVImportError("O arquivo excede o limite de 10 MB.")

    try:
        decoded = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise CSVImportError(
            "O arquivo precisa estar codificado em UTF-8."
        ) from exc

    try:
        reader = csv.DictReader(
            io.StringIO(decoded, newline=""),
            strict=True,
        )

        if not reader.fieldnames:
            raise CSVImportError("O CSV não possui cabeçalho.")

        if len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise CSVImportError("O CSV possui nomes de colunas duplicados.")

        missing_columns = CSV_COLUMNS - set(reader.fieldnames)

        if missing_columns:
            raise CSVImportError(
                "Colunas ausentes: " + ", ".join(sorted(missing_columns))
            )

        return list(reader)

    except csv.Error as exc:
        raise CSVImportError(
            "Não foi possível interpretar o arquivo CSV."
        ) from exc


def generate_reconciliation_assessments(
    db: Session,
    observations: list[AssetObservation],
) -> None:
    assessments = []

    for observation in observations:
        candidates_by_asset = find_candidate_observations(
            db,
            observation,
        )

        for asset_id, candidate_observations in candidates_by_asset.items():
            for candidate_observation in candidate_observations:
                comparison = compare_observations(
                    observation,
                    candidate_observation,
                )

                if comparison is None:
                    continue

                classification, reasons = comparison

                assessments.append(
                    ReconciliationAssessment(
                        observation=observation,
                        candidate_observation=candidate_observation,
                        candidate_asset_id=asset_id,
                        classification=classification,
                        reasons=reasons,
                    )
                )

    if assessments:
        db.add_all(assessments)
        db.flush()

        for assessment in assessments:
            process_reconciliation_assessment(db, assessment)

def import_csv(
    db: Session,
    *,
    data_source_id,
    filename: str,
    content: bytes,
    scan_execution_id=None,
    new_collection: bool = False,
) -> tuple[ImportBatch, bool]:
    file_hash = calculate_file_hash(content)

    if scan_execution_id is not None or not new_collection:
        filters = [
            ImportBatch.data_source_id == data_source_id,
            ImportBatch.file_hash == file_hash,
        ]

        if scan_execution_id is not None:
            filters.append(
                ImportBatch.scan_execution_id == scan_execution_id
            )
        else:
            filters.append(ImportBatch.scan_execution_id.is_(None))

        existing_batch = db.scalar(
            select(ImportBatch).where(*filters)
        )

        if existing_batch is not None:
            return existing_batch, True

    rows = parse_csv(content)

    if not rows:
        raise CSVImportError("O arquivo não contém registros.")

    batch = ImportBatch(
        data_source_id=data_source_id,
        scan_execution_id=scan_execution_id,
        filename=filename[:255],
        file_hash=file_hash,
        status=ImportBatchStatus.PROCESSING,
        total_records=len(rows),
        processed_records=0,
        error_details={"rows": []},
    )

    db.add(batch)
    db.flush()

    errors = []
    seen_source_ids = set()
    seen_fingerprints = set()
    observations = []

    for line_number, row in enumerate(rows, start=2):
        try:
            if None in row:
                raise ValueError(
                    "A linha possui mais valores que o cabeçalho."
                )

            normalized = normalize_row(row)

            source_record_id = normalized["source_record_id"]
            fingerprint = create_fingerprint(normalized)

            if source_record_id and source_record_id in seen_source_ids:
                raise ValueError(
                    "Identificador de origem repetido neste arquivo."
                )

            if fingerprint in seen_fingerprints:
                raise ValueError("Registro duplicado neste arquivo.")

            if source_record_id:
                seen_source_ids.add(source_record_id)

            seen_fingerprints.add(fingerprint)

            observations.append(
                AssetObservation(
                    data_source_id=data_source_id,
                    import_batch_id=batch.id,
                    source_record_id=source_record_id,
                    record_fingerprint=fingerprint,
                    observed_at=normalized["observed_at"],
                    hostname=normalized["hostname"],
                    ip_address=normalized["ip_address"],
                    mac_address=normalized["mac_address"],
                    operating_system=normalized["operating_system"],
                    raw_data=dict(row),
                )
            )

        except (ValueError, TypeError) as exc:
            errors.append({
                "line": line_number,
                "message": str(exc),
            })

    if observations:
        db.add_all(observations)
        db.flush()

        generate_reconciliation_assessments(db, observations)

    batch.processed_records = len(observations)
    batch.error_details = {"rows": errors} if errors else None

    if errors and observations:
        batch.status = ImportBatchStatus.COMPLETED_WITH_ERRORS
    elif errors:
        batch.status = ImportBatchStatus.FAILED
    else:
        batch.status = ImportBatchStatus.COMPLETED

    db.flush()

    return batch, False