"""add comment url

Revision ID: b7c1e4a90d22
Revises: 24705f2e241b
Create Date: 2026-11-05 19:55:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = 'b7c1e4a90d22'
down_revision: str | Sequence[str] | None = '24705f2e241b'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('comments', sa.Column('url', sa.Text(), nullable=True))
    op.execute(
        "UPDATE comments SET url = 'https://www.reddit.com/missing-comment-url/' || reddit_id WHERE url IS NULL"
    )
    op.alter_column('comments', 'url', nullable=False)


def downgrade() -> None:
    op.drop_column('comments', 'url')
