"""user avatar cache columns

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-09 12:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("avatar_key", sa.String(length=128), nullable=True))
    op.add_column("users", sa.Column("avatar_file_uid", sa.String(length=64), nullable=True))
    op.add_column(
        "users", sa.Column("avatar_checked_at", sa.DateTime(timezone=True), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("users", "avatar_checked_at")
    op.drop_column("users", "avatar_file_uid")
    op.drop_column("users", "avatar_key")
