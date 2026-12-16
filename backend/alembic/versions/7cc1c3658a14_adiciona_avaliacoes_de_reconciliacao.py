"""adiciona avaliacoes de reconciliacao

Revision ID: 7cc1c3658a14
Revises: 11e7ed63e18d
Create Date: 2026-12-16 00:12:23.512225
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from sqlalchemy.dialects import postgresql


revision: str = "7cc1c3658a14"
down_revision: Union[str, None] = "11e7ed63e18d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "reconciliation_assessments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("observation_id", sa.Uuid(), nullable=False),
        sa.Column("candidate_asset_id", sa.Uuid(), nullable=False),
        sa.Column(
            "classification",
            sa.Enum(
                "confirmed",
                "probable",
                "conflicting",
                name="reconciliation_classification",
            ),
            nullable=False,
        ),
        sa.Column(
            "reasons",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "evaluated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["candidate_asset_id"],
            ["assets.id"],
            name=op.f(
                "fk_reconciliation_assessments_candidate_asset_id_assets"
            ),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["observation_id"],
            ["asset_observations.id"],
            name=op.f(
                "fk_reconciliation_assessments_observation_id_asset_observations"
            ),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint(
            "id",
            name=op.f("pk_reconciliation_assessments"),
        ),
    )

    op.create_index(
        "ix_reconciliation_assessments_candidate_asset_id",
        "reconciliation_assessments",
        ["candidate_asset_id"],
        unique=False,
    )
    op.create_index(
        "ix_reconciliation_assessments_evaluated_at",
        "reconciliation_assessments",
        ["evaluated_at"],
        unique=False,
    )
    op.create_index(
        "ix_reconciliation_assessments_observation_id",
        "reconciliation_assessments",
        ["observation_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_reconciliation_assessments_observation_id",
        table_name="reconciliation_assessments",
    )
    op.drop_index(
        "ix_reconciliation_assessments_evaluated_at",
        table_name="reconciliation_assessments",
    )
    op.drop_index(
        "ix_reconciliation_assessments_candidate_asset_id",
        table_name="reconciliation_assessments",
    )
    op.drop_table("reconciliation_assessments")
    op.execute("DROP TYPE IF EXISTS reconciliation_classification")