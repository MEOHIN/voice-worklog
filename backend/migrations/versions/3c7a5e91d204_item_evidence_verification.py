"""item evidence verification

Revision ID: 3c7a5e91d204
Revises: f982b1386048
Create Date: 2026-12-22

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "3c7a5e91d204"
down_revision: str | Sequence[str] | None = "f982b1386048"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("journal_items", schema=None) as batch_op:
        batch_op.add_column(sa.Column("evidence_status", sa.String(length=10), nullable=True))
        batch_op.add_column(sa.Column("evidence_score", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("evidence_start", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("evidence_end", sa.Integer(), nullable=True))
        batch_op.add_column(
            sa.Column(
                "evidence_acknowledged", sa.Boolean(), server_default=sa.false(), nullable=False
            )
        )

    # 이미 있던 AI 항목: 인용이 받아 적은 글에 그대로 있으면 VERIFIED, 아니면 NOT_FOUND
    op.execute(
        """
        UPDATE journal_items SET evidence_start = (
            SELECT instr(t.text, journal_items.evidence_quote) - 1 FROM transcripts t
            WHERE t.recording_id = journal_items.recording_id
        ) WHERE evidence_quote IS NOT NULL
        """
    )
    op.execute(
        """
        UPDATE journal_items SET
            evidence_status = CASE WHEN evidence_start >= 0 THEN 'VERIFIED' ELSE 'NOT_FOUND' END,
            evidence_score = CASE WHEN evidence_start >= 0 THEN 100 ELSE 0 END,
            evidence_end = CASE WHEN evidence_start >= 0
                THEN evidence_start + length(evidence_quote) END,
            evidence_start = CASE WHEN evidence_start >= 0 THEN evidence_start END
        WHERE evidence_quote IS NOT NULL
        """
    )


def downgrade() -> None:
    with op.batch_alter_table("journal_items", schema=None) as batch_op:
        batch_op.drop_column("evidence_acknowledged")
        batch_op.drop_column("evidence_end")
        batch_op.drop_column("evidence_start")
        batch_op.drop_column("evidence_score")
        batch_op.drop_column("evidence_status")
