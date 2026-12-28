"""protege imutabilidade do historico de findings

Revision ID: d40943204f64
Revises: b5d22a8fc766
Create Date: 2026-12-28 16:53:37.545885
"""

from typing import Sequence, Union

from alembic import op


revision: str = "d40943204f64"
down_revision: Union[str, None] = "b5d22a8fc766"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE FUNCTION prevent_finding_status_history_mutation()
        RETURNS TRIGGER
        LANGUAGE plpgsql
        AS $$
        BEGIN
            RAISE EXCEPTION
                'Finding status history is immutable';
        END;
        $$
    """)

    op.execute("""
        CREATE TRIGGER trg_finding_status_history_immutable
        BEFORE UPDATE OR DELETE
        ON finding_status_history
        FOR EACH ROW
        EXECUTE FUNCTION prevent_finding_status_history_mutation()
    """)


def downgrade() -> None:
    op.execute("""
        DROP TRIGGER trg_finding_status_history_immutable
        ON finding_status_history
    """)

    op.execute("""
        DROP FUNCTION prevent_finding_status_history_mutation()
    """)