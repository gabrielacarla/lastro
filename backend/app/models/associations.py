from sqlalchemy import Column, ForeignKey, Table, Uuid

from app.database import Base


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


finding_assessments = Table(
    "finding_assessments",
    Base.metadata,
    Column(
        "finding_id",
        Uuid(as_uuid=True),
        ForeignKey("findings.id", ondelete="RESTRICT"),
        primary_key=True,
    ),
    Column(
        "assessment_id",
        Uuid(as_uuid=True),
        ForeignKey("reconciliation_assessments.id", ondelete="RESTRICT"),
        primary_key=True,
    ),
)