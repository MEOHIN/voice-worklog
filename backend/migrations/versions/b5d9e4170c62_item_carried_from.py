"""item carried_from_item_id

Revision ID: b5d9e4170c62
Revises: 8f21c06b7ae3
Create Date: 2026-12-22

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b5d9e4170c62"
down_revision: str | Sequence[str] | None = "8f21c06b7ae3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("journal_items", schema=None) as batch_op:
        batch_op.add_column(sa.Column("carried_from_item_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_journal_items_carried_from",
            "journal_items",
            ["carried_from_item_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_index(
            "ux_journal_items_carried_from", ["carried_from_item_id"], unique=True
        )


def downgrade() -> None:
    with op.batch_alter_table("journal_items", schema=None) as batch_op:
        batch_op.drop_index("ux_journal_items_carried_from")
        batch_op.drop_constraint("fk_journal_items_carried_from", type_="foreignkey")
        batch_op.drop_column("carried_from_item_id")
