"""Create the favorites and recents tables.

Revision ID: a1c4e7b2d935
Revises: f7b2d5e8a194
Create Date: 2026-12-11
"""

import sqlalchemy as sa
from alembic import op

revision = "a1c4e7b2d935"
down_revision = "f7b2d5e8a194"
branch_labels = None
depends_on = None


def _trip_columns() -> list:
    """Build the columns shared by the two tables.

    @return: new column objects for one table.
    @rtype: list
    """
    return [
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("origin_stop_id", sa.Integer(), sa.ForeignKey("stops.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "destination_stop_id", sa.Integer(), sa.ForeignKey("stops.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("saved_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    ]


def upgrade() -> None:
    """Create the favorites, one per user and trip, and the recent trips of each user."""
    op.create_table(
        "favorites",
        *_trip_columns(),
        sa.UniqueConstraint("user_id", "origin_stop_id", "destination_stop_id", name="uq_favorites_user_trip"),
    )
    op.create_table("recents", *_trip_columns())
    op.create_index("ix_recents_user_id_id", "recents", ["user_id", "id"])


def downgrade() -> None:
    """Drop the recents and favorites tables, together with their indexes."""
    op.drop_table("recents")
    op.drop_table("favorites")
