from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    String,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import FindingStatus

if TYPE_CHECKING:
    from app.models.findings import Finding


class FindingStatusHistory(Base):
    __tablename__ = "finding_status_history"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    finding_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("findings.id", ondelete="RESTRICT"),
        nullable=False,
    )
    previous_status: Mapped[FindingStatus | None] = mapped_column(
        SAEnum(
            FindingStatus,
            name="finding_status",
            values_callable=lambda values: [item.value for item in values],
        ),
    )
    new_status: Mapped[FindingStatus] = mapped_column(
        SAEnum(
            FindingStatus,
            name="finding_status",
            values_callable=lambda values: [item.value for item in values],
        ),
        nullable=False,
    )
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    reason: Mapped[str | None] = mapped_column(
        String(2000),
    )

    finding: Mapped[Finding] = relationship(
        back_populates="status_history",
    )