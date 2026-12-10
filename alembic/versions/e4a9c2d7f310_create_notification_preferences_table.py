"""Create the notification_preferences table.

Revision ID: e4a9c2d7f310
Revises: d8e3b6f1a527
Create Date: 2026-12-08
"""

import sqlalchemy as sa
from alembic import op

revision = "e4a9c2d7f310"
down_revision = "d8e3b6f1a527"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create the notification_preferences table, one row per user."""
    op.create_table(
        "notification_preferences",
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("bus", sa.Boolean(), nullable=False),
        sa.Column("service_changes", sa.Boolean(), nullable=False),
        sa.Column("favorites", sa.Boolean(), nullable=False),
        sa.Column("stops", sa.Boolean(), nullable=False),
        sa.Column("operational", sa.Boolean(), nullable=False),
    )


def downgrade() -> None:
    """Drop the notification_preferences table."""
    op.drop_table("notification_preferences")
