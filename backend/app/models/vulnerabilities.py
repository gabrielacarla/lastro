from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.assets import AssetObservation
    from app.models.sources import ScanExecution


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