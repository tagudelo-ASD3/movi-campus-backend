"""Create the revoked_tokens table for the logout.

Revision ID: c2f7a4d9e813
Revises: b5d1f2a8c946
Create Date: 2026-12-08
"""

import sqlalchemy as sa
from alembic import op

revision = "c2f7a4d9e813"
down_revision = "b5d1f2a8c946"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create the revoked_tokens table with an index on the expiration."""
    op.create_table(
        "revoked_tokens",
        sa.Column("token_id", sa.String(32), primary_key=True),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_revoked_tokens_expires_at", "revoked_tokens", ["expires_at"])


def downgrade() -> None:
    """Drop the revoked_tokens table."""
    op.drop_index("ix_revoked_tokens_expires_at", table_name="revoked_tokens")
    op.drop_table("revoked_tokens")
