from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Index,
    String,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.associations import finding_assessments
from app.models.enums import (
    ReconciliationClassification,
    ReconciliationDecisionStatus,
)

if TYPE_CHECKING:
    from app.models.assets import Asset, AssetObservation
    from app.models.findings import Finding


class ReconciliationAssessment(Base):
    __tablename__ = "reconciliation_assessments"
    __table_args__ = (
        Index(
            "ix_reconciliation_assessments_observation_id",
            "observation_id",
        ),
        Index(
            "ix_reconciliation_assessments_candidate_asset_id",
            "candidate_asset_id",
        ),
        Index(
            "ix_reconciliation_assessments_candidate_observation_id",
            "candidate_observation_id",
        ),
        Index(
            "ix_reconciliation_assessments_evaluated_at",
            "evaluated_at",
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
    candidate_asset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("assets.id", ondelete="RESTRICT"),
        nullable=False,
    )
    candidate_observation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("asset_observations.id", ondelete="RESTRICT"),
    )
    classification: Mapped[ReconciliationClassification] = mapped_column(
        SAEnum(
            ReconciliationClassification,
            name="reconciliation_classification",
            values_callable=lambda values: [item.value for item in values],
        ),
        nullable=False,
    )
    reasons: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
    )
    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    observation: Mapped[AssetObservation] = relationship(
        back_populates="reconciliation_assessments",
        foreign_keys=[observation_id],
    )
    candidate_observation: Mapped[AssetObservation | None] = relationship(
        back_populates="candidate_reconciliation_assessments",
        foreign_keys=[candidate_observation_id],
    )
    candidate_asset: Mapped[Asset] = relationship(
        back_populates="reconciliation_assessments",
    )
    findings: Mapped[list[Finding]] = relationship(
        secondary=finding_assessments,
        back_populates="assessments",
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