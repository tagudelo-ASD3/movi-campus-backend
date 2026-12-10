"""Allow users without password, created with Google or Apple.

Revision ID: b5d1f2a8c946
Revises: a7c3e91b4d20
Create Date: 2026-12-08
"""

import sqlalchemy as sa
from alembic import op

revision = "b5d1f2a8c946"
down_revision = "a7c3e91b4d20"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Make users.password_hash nullable."""
    op.alter_column("users", "password_hash", existing_type=sa.String(255), nullable=True)


def downgrade() -> None:
    """Make users.password_hash required again; it fails if an account has no password."""
    op.alter_column("users", "password_hash", existing_type=sa.String(255), nullable=False)
