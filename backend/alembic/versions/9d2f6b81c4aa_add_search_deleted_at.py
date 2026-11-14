"""add search deleted_at

Revision ID: 9d2f6b81c4aa
Revises: 7c41f8a2d6e9
Create Date: 2026-11-14 11:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "9d2f6b81c4aa"
down_revision: Union[str, Sequence[str], None] = "7c41f8a2d6e9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "searches",
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("searches", "deleted_at")
