"""adiciona historico de status dos findings

Revision ID: b5d22a8fc766
Revises: 611caac44431
Create Date: 2026-12-28 16:14:05.789691
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = 'b5d22a8fc766'
down_revision: Union[str, None] = '611caac44431'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'finding_status_history',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('finding_id', sa.Uuid(), nullable=False),
        sa.Column(
            'previous_status',
            postgresql.ENUM(
                'open',
                'resolved',
                'dismissed',
                name='finding_status',
                create_type=False,
            ),
            nullable=True,
        ),
        sa.Column(
            'new_status',
            postgresql.ENUM(
                'open',
                'resolved',
                'dismissed',
                name='finding_status',
                create_type=False,
            ),
            nullable=False,
        ),
        sa.Column(
            'changed_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.Column('reason', sa.String(length=2000), nullable=True),
        sa.ForeignKeyConstraint(
            ['finding_id'],
            ['findings.id'],
            name=op.f('fk_finding_status_history_finding_id_findings'),
            ondelete='RESTRICT',
        ),
        sa.PrimaryKeyConstraint(
            'id',
            name=op.f('pk_finding_status_history'),
        ),
    )

    # Registra a abertura de todos os Findings existentes.
    op.execute(
        sa.text("""
            INSERT INTO finding_status_history (
                id,
                finding_id,
                previous_status,
                new_status,
                changed_at,
                reason
            )
            SELECT
                gen_random_uuid(),
                id,
                NULL,
                'open',
                created_at,
                NULL
            FROM findings
        """)
    )

    # Registra o encerramento dos Findings já resolvidos.
    op.execute(
        sa.text("""
            INSERT INTO finding_status_history (
                id,
                finding_id,
                previous_status,
                new_status,
                changed_at,
                reason
            )
            SELECT
                gen_random_uuid(),
                id,
                'open',
                'resolved',
                resolved_at,
                NULL
            FROM findings
            WHERE status = 'resolved'
        """)
    )

    # Registra o descarte dos Findings já descartados.
    op.execute(
        sa.text("""
            INSERT INTO finding_status_history (
                id,
                finding_id,
                previous_status,
                new_status,
                changed_at,
                reason
            )
            SELECT
                gen_random_uuid(),
                id,
                'open',
                'dismissed',
                dismissed_at,
                NULL
            FROM findings
            WHERE status = 'dismissed'
        """)
    )


def downgrade() -> None:
    op.drop_table('finding_status_history')