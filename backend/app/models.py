from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Index,
    Integer,
    String,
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