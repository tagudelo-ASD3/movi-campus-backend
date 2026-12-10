"""Add the profile photo URL to the users table.

Revision ID: d8e3b6f1a527
Revises: c2f7a4d9e813
Create Date: 2026-12-08
"""

import sqlalchemy as sa
from alembic import op

revision = "d8e3b6f1a527"
down_revision = "c2f7a4d9e813"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add the nullable users.photo_url column."""
    op.add_column("users", sa.Column("photo_url", sa.String(255), nullable=True))


def downgrade() -> None:
    """Drop the users.photo_url column."""
    op.drop_column("users", "photo_url")
