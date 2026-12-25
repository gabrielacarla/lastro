from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    DateTime,
    ForeignKey,
    func,
    Index,
    String,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import INET, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.associations import finding_observations

if TYPE_CHECKING:
    from app.models.findings import Finding
    from app.models.reconciliation import (
        ReconciliationAssessment,
        ReconciliationDecision,
    )
    from app.models.sources import DataSource, ImportBatch
    from app.models.vulnerabilities import VulnerabilityOccurrence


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

    reconciliation_assessments: Mapped[list[ReconciliationAssessment]] = (
        relationship(
            back_populates="candidate_asset",
        )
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
    reconciliation_assessments: Mapped[list[ReconciliationAssessment]] = (
        relationship(
            back_populates="observation",
            foreign_keys="ReconciliationAssessment.observation_id",
        )
    )
    candidate_reconciliation_assessments: Mapped[
        list[ReconciliationAssessment]
    ] = relationship(
        back_populates="candidate_observation",
        foreign_keys="ReconciliationAssessment.candidate_observation_id",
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