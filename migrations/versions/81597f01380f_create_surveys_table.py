"""create surveys table

Revision ID: 81597f01380f
Revises:
Create Date: 2026-12-15 12:38:30.689494

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "81597f01380f"  # pragma: allowlist secret
down_revision: str | Sequence[str] | None = None  # pragma: allowlist secret
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "surveys",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("title", sa.String(200), nullable=False),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("surveys")
