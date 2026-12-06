from __future__ import annotations

import enum
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Table,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import INET, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class DataSourceType(str, enum.Enum):
    INVENTORY = "inventory"
    CMDB = "cmdb"
    DISCOVERY = "discovery"
    VULNERABILITY_SCANNER = "vulnerability_scanner"
    OTHER = "other"


class ImportBatchStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    COMPLETED_WITH_ERRORS = "completed_with_errors"
    FAILED = "failed"


class ScanExecutionStatus(str, enum.Enum):
    COMPLETED = "completed"
    PARTIAL = "partial"
    FAILED = "failed"


class ReconciliationDecisionStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"


class FindingType(str, enum.Enum):
    ASSET_NOT_IN_INVENTORY = "asset_not_in_inventory"
    ASSET_IDENTITY_CONFLICT = "asset_identity_conflict"
    ASSET_ATTRIBUTE_CHANGED = "asset_attribute_changed"
    ASSET_NOT_OBSERVED = "asset_not_observed"
    POSSIBLE_DUPLICATE_ASSET = "possible_duplicate_asset"
    VULNERABILITY_STILL_PRESENT = "vulnerability_still_present"
    VULNERABILITY_NOT_OBSERVED = "vulnerability_not_observed"


class FindingStatus(str, enum.Enum):
    OPEN = "open"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"


finding_observations = Table(
    "finding_observations",
    Base.metadata,
    Column(
        "finding_id",
        Uuid(as_uuid=True),
        ForeignKey("findings.id", ondelete="RESTRICT"),
        primary_key=True,
    ),
    Column(
        "observation_id",
        Uuid(as_uuid=True),
        ForeignKey("asset_observations.id", ondelete="RESTRICT"),
        primary_key=True,
    ),
)


class DataSource(Base):
    __tablename__ = "data_sources"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    source_type: Mapped[DataSourceType] = mapped_column(
        SAEnum(
            DataSourceType,
            name="data_source_type",
            values_callable=lambda values: [item.value for item in values],
        ),
        nullable=False,
    )
    description: Mapped[str | None] = mapped_column(String(500))
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    import_batches: Mapped[list[ImportBatch]] = relationship(
        back_populates="data_source",
    )
    scan_executions: Mapped[list[ScanExecution]] = relationship(
        back_populates="data_source",
    )
    observations: Mapped[list[AssetObservation]] = relationship(
        back_populates="data_source",
    )


class ScanExecution(Base):
    __tablename__ = "scan_executions"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    data_source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("data_sources.id", ondelete="RESTRICT"),
        nullable=False,
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
    )
    status: Mapped[ScanExecutionStatus] = mapped_column(
        SAEnum(
            ScanExecutionStatus,
            name="scan_execution_status",
            values_callable=lambda values: [item.value for item in values],
        ),
        nullable=False,
    )
    scope: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    data_source: Mapped[DataSource] = relationship(
        back_populates="scan_executions",
    )
    import_batches: Mapped[list[ImportBatch]] = relationship(
        back_populates="scan_execution",
    )
    vulnerability_occurrences: Mapped[list[VulnerabilityOccurrence]] = relationship(
        back_populates="scan_execution",
    )


class ImportBatch(Base):
    __tablename__ = "import_batches"
    __table_args__ = (
        Index("ix_import_batches_file_hash", "file_hash"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    data_source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("data_sources.id", ondelete="RESTRICT"),
        nullable=False,
    )
    scan_execution_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("scan_executions.id", ondelete="RESTRICT"),
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[ImportBatchStatus] = mapped_column(
        SAEnum(
            ImportBatchStatus,
            name="import_batch_status",
            values_callable=lambda values: [item.value for item in values],
        ),
        default=ImportBatchStatus.PENDING,
        nullable=False,
    )
    total_records: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    processed_records: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    error_details: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    imported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    data_source: Mapped[DataSource] = relationship(
        back_populates="import_batches",
    )
    scan_execution: Mapped[ScanExecution | None] = relationship(
        back_populates="import_batches",
    )
    observations: Mapped[list[AssetObservation]] = relationship(
        back_populates="import_batch",
    )


class Asset(Base):
    __tablename__ = "assets"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    label: Mapped[str | None] = mapped_column(String(255))
    notes: Mapped[str | None] = mapped_column(String(2000))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    reconciliation_decisions: Mapped[list[ReconciliationDecision]] = relationship(
        back_populates="asset",
    )


class AssetObservation(Base):
    __tablename__ = "asset_observations"
    __table_args__ = (
        Index(
            "uq_observations_batch_source_record",
            "import_batch_id",
            "source_record_id",
            unique=True,
            postgresql_where=text(
                "import_batch_id IS NOT NULL AND source_record_id IS NOT NULL"
            ),
        ),
        Index(
            "uq_observations_batch_fingerprint",
            "import_batch_id",
            "record_fingerprint",
            unique=True,
            postgresql_where=text(
                "import_batch_id IS NOT NULL AND record_fingerprint IS NOT NULL"
            ),
        ),
        Index("ix_asset_observations_data_source_id", "data_source_id"),
        Index("ix_asset_observations_observed_at", "observed_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    data_source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("data_sources.id", ondelete="RESTRICT"),
        nullable=False,
    )
    import_batch_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("import_batches.id", ondelete="RESTRICT"),
    )
    source_record_id: Mapped[str | None] = mapped_column(String(255))
    record_fingerprint: Mapped[str | None] = mapped_column(String(64))
    observed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
    )
    hostname: Mapped[str | None] = mapped_column(String(253))
    ip_address: Mapped[str | None] = mapped_column(INET)
    mac_address: Mapped[str | None] = mapped_column(String(17))
    operating_system: Mapped[str | None] = mapped_column(String(255))
    raw_data: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    data_source: Mapped[DataSource] = relationship(
        back_populates="observations",
    )
    import_batch: Mapped[ImportBatch | None] = relationship(
        back_populates="observations",
    )
    reconciliation_decisions: Mapped[list[ReconciliationDecision]] = relationship(
        back_populates="observation",
    )
    findings: Mapped[list[Finding]] = relationship(
        secondary=finding_observations,
        back_populates="observations",
    )
    vulnerability_occurrences: Mapped[list[VulnerabilityOccurrence]] = relationship(
        back_populates="asset_observation",
    )


class ReconciliationDecision(Base):
    __tablename__ = "reconciliation_decisions"
    __table_args__ = (
        CheckConstraint(
            "superseded_by_id IS NULL OR superseded_by_id <> id",
            name="not_self_superseded",
        ),
        Index(
            "uq_reconciliation_decisions_active_confirmation",
            "observation_id",
            unique=True,
            postgresql_where=text(
                "status = 'confirmed' AND superseded_by_id IS NULL"
            ),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    observation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("asset_observations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    asset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("assets.id", ondelete="RESTRICT"),
        nullable=False,
    )
    status: Mapped[ReconciliationDecisionStatus] = mapped_column(
        SAEnum(
            ReconciliationDecisionStatus,
            name="reconciliation_decision_status",
            values_callable=lambda values: [item.value for item in values],
        ),
        nullable=False,
    )
    justification: Mapped[str | None] = mapped_column(String(2000))
    decided_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
    )
    superseded_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("reconciliation_decisions.id", ondelete="RESTRICT"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    observation: Mapped[AssetObservation] = relationship(
        back_populates="reconciliation_decisions",
    )
    asset: Mapped[Asset] = relationship(
        back_populates="reconciliation_decisions",
    )
    superseded_by: Mapped[ReconciliationDecision | None] = relationship(
        remote_side="ReconciliationDecision.id",
        foreign_keys=[superseded_by_id],
        back_populates="supersedes",
    )
    supersedes: Mapped[list[ReconciliationDecision]] = relationship(
        foreign_keys=[superseded_by_id],
        back_populates="superseded_by",
    )


class Finding(Base):
    __tablename__ = "findings"
    __table_args__ = (
        CheckConstraint(
            """
            (status = 'open' AND resolved_at IS NULL AND dismissed_at IS NULL)
            OR (status = 'resolved' AND resolved_at IS NOT NULL AND dismissed_at IS NULL)
            OR (status = 'dismissed' AND resolved_at IS NULL AND dismissed_at IS NOT NULL)
            """,
            name="status_timestamps",
        ),
        CheckConstraint(
            "recurrence_of_id IS NULL OR recurrence_of_id <> id",
            name="not_own_recurrence",
        ),
        Index(
            "uq_findings_open_identity_key",
            "identity_key",
            unique=True,
            postgresql_where=text("status = 'open'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    finding_type: Mapped[FindingType] = mapped_column(
        SAEnum(
            FindingType,
            name="finding_type",
            values_callable=lambda values: [item.value for item in values],
        ),
        nullable=False,
    )
    status: Mapped[FindingStatus] = mapped_column(
        SAEnum(
            FindingStatus,
            name="finding_status",
            values_callable=lambda values: [item.value for item in values],
        ),
        default=FindingStatus.OPEN,
        nullable=False,
    )
    identity_key: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(String(2000), nullable=False)
    first_detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    last_detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
    )
    dismissed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
    )
    recurrence_of_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("findings.id", ondelete="RESTRICT"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    observations: Mapped[list[AssetObservation]] = relationship(
        secondary=finding_observations,
        back_populates="findings",
    )
    recurrence_of: Mapped[Finding | None] = relationship(
        remote_side="Finding.id",
        foreign_keys=[recurrence_of_id],
        back_populates="recurrences",
    )
    recurrences: Mapped[list[Finding]] = relationship(
        foreign_keys=[recurrence_of_id],
        back_populates="recurrence_of",
    )


class Vulnerability(Base):
    __tablename__ = "vulnerabilities"
    __table_args__ = (
        CheckConstraint(
            "cvss_score IS NULL OR (cvss_score >= 0 AND cvss_score <= 10)",
            name="cvss_score_range",
        ),
        Index(
            "uq_vulnerabilities_cve_id",
            "cve_id",
            unique=True,
            postgresql_where=text("cve_id IS NOT NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    cve_id: Mapped[str | None] = mapped_column(String(32))
    description: Mapped[str | None] = mapped_column(String)
    cvss_version: Mapped[str | None] = mapped_column(String(10))
    cvss_score: Mapped[Decimal | None] = mapped_column(Numeric(3, 1))
    severity: Mapped[str | None] = mapped_column(String(20))
    source: Mapped[str] = mapped_column(String(120), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    occurrences: Mapped[list[VulnerabilityOccurrence]] = relationship(
        back_populates="vulnerability",
    )


class VulnerabilityOccurrence(Base):
    __tablename__ = "vulnerability_occurrences"
    __table_args__ = (
        Index(
            "ix_vulnerability_occurrences_vulnerability_id",
            "vulnerability_id",
        ),
        Index(
            "ix_vulnerability_occurrences_asset_observation_id",
            "asset_observation_id",
        ),
        Index(
            "ix_vulnerability_occurrences_scan_execution_id",
            "scan_execution_id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    vulnerability_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("vulnerabilities.id", ondelete="RESTRICT"),
        nullable=False,
    )
    asset_observation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("asset_observations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    scan_execution_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("scan_executions.id", ondelete="RESTRICT"),
    )
    detected_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
    )

    vulnerability: Mapped[Vulnerability] = relationship(
        back_populates="occurrences",
    )
    asset_observation: Mapped[AssetObservation] = relationship(
        back_populates="vulnerability_occurrences",
    )
    scan_execution: Mapped[ScanExecution | None] = relationship(
        back_populates="vulnerability_occurrences",
    )