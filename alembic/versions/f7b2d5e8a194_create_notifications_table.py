"""Create the notifications table for the inbox.

Revision ID: f7b2d5e8a194
Revises: e4a9c2d7f310
Create Date: 2026-12-08
"""

import sqlalchemy as sa
from alembic import op

revision = "f7b2d5e8a194"
down_revision = "e4a9c2d7f310"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create the notifications table with an index by user and date."""
    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("type", sa.String(20), nullable=False),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("message", sa.String(500), nullable=False),
        sa.Column("read", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_notifications_user_id_created_at", "notifications", ["user_id", "created_at"])


def downgrade() -> None:
    """Drop the notifications table; MySQL drops its indexes with it."""
    op.drop_table("notifications")
