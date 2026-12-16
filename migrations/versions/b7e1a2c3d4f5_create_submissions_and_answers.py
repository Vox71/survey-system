"""create submissions and answers tables

Revision ID: b7e1a2c3d4f5
Revises: 81597f01380f
Create Date: 2026-12-16 13:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b7e1a2c3d4f5"  # pragma: allowlist secret
down_revision: str | Sequence[str] | None = "81597f01380f"  # pragma: allowlist secret
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "submissions",
        sa.Column("id", sa.BigInteger, primary_key=True),
        sa.Column("survey_slug", sa.String(100), nullable=False),
        sa.Column("survey_version", sa.Integer, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_submissions_survey",
        "submissions",
        ["survey_slug", "survey_version"],
    )

    op.create_table(
        "answers",
        sa.Column("id", sa.BigInteger, primary_key=True),
        sa.Column(
            "submission_id",
            sa.BigInteger,
            sa.ForeignKey("submissions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("block_id", sa.String(100), nullable=False),
        sa.Column("option_id", sa.String(100), nullable=False),
        sa.UniqueConstraint(
            "submission_id",
            "block_id",
            "option_id",
            name="uq_answers_submission_block_option",
        ),
    )
    op.create_index("ix_answers_submission_id", "answers", ["submission_id"])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_answers_submission_id", table_name="answers")
    op.drop_table("answers")
    op.drop_index("ix_submissions_survey", table_name="submissions")
    op.drop_table("submissions")
