"""one pending search per user

Revision ID: e7b3c91a5d28
Revises: 9d2f6b81c4aa
Create Date: 2026-11-16 17:10:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "e7b3c91a5d28"
down_revision: str | Sequence[str] | None = "9d2f6b81c4aa"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "uq_searches_one_pending_per_user",
        "searches",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("status = 'pending'"),
    )


def downgrade() -> None:
    op.drop_index("uq_searches_one_pending_per_user", table_name="searches")
