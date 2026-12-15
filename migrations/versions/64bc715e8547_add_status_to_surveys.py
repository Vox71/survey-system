"""add status to surveys

Revision ID: 64bc715e8547
Revises: 81597f01380f
Create Date: 2026-12-15 15:04:31.716012

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "64bc715e8547"  # pragma: allowlist secret
down_revision: str | Sequence[str] | None = "81597f01380f"  # pragma: allowlist secret
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "surveys",
        sa.Column("status", sa.String(20), nullable=False, server_default="new"),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("surveys", "status")
