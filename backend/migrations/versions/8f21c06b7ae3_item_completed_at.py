"""item completed_at

Revision ID: 8f21c06b7ae3
Revises: 3c7a5e91d204
Create Date: 2026-12-22

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "8f21c06b7ae3"
down_revision: str | Sequence[str] | None = "3c7a5e91d204"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("journal_items", schema=None) as batch_op:
        batch_op.add_column(sa.Column("completed_at", sa.DateTime(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("journal_items", schema=None) as batch_op:
        batch_op.drop_column("completed_at")
