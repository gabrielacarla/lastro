from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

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
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.associations import finding_assessments, finding_observations
from app.models.enums import FindingStatus, FindingType

if TYPE_CHECKING:
    from app.models.assets import AssetObservation
    from app.models.finding_status_history import FindingStatusHistory
    from app.models.reconciliation import ReconciliationAssessment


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
    assessments: Mapped[list[ReconciliationAssessment]] = relationship(
        secondary=finding_assessments,
        back_populates="findings",
    )
    status_history: Mapped[list[FindingStatusHistory]] = relationship(
        back_populates="finding",
        order_by="FindingStatusHistory.changed_at",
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