"""add search status and error

Revision ID: 7c41f8a2d6e9
Revises: b7c1e4a90d22
Create Date: 2026-11-14 10:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "7c41f8a2d6e9"
down_revision: Union[str, Sequence[str], None] = "b7c1e4a90d22"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "searches",
        sa.Column("status", sa.String(length=20), server_default="pending", nullable=False),
    )
    op.add_column("searches", sa.Column("error", sa.Text(), nullable=True))
    op.execute(
        """
        UPDATE searches
        SET status = CASE
            WHEN response IS NOT NULL THEN 'done'
            ELSE 'failed'
        END
        """
    )


def downgrade() -> None:
    op.drop_column("searches", "error")
    op.drop_column("searches", "status")
