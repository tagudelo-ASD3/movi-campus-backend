"""Create the users table.

Revision ID: a7c3e91b4d20
Revises: 3f2a9c1d7b64
Create Date: 2026-12-03
"""

import sqlalchemy as sa
from alembic import op

revision = "a7c3e91b4d20"
down_revision = "3f2a9c1d7b64"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create the users table with a unique email."""
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("email"),
    )


def downgrade() -> None:
    """Drop the users table."""
    op.drop_table("users")
