"""Create transit tables: stops, routes, buses and route_stops.

Revision ID: 3f2a9c1d7b64
Revises:
Create Date: 2026-12-02
"""

import sqlalchemy as sa
from alembic import op

revision = "3f2a9c1d7b64"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    """Create the transit tables."""
    op.create_table(
        "stops",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("name_normalized", sa.String(120), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.UniqueConstraint("name"),
    )
    op.create_index("ix_stops_name_normalized", "stops", ["name_normalized"])

    op.create_table(
        "routes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("color", sa.String(20), nullable=False),
        sa.Column("schedule", sa.JSON(), nullable=False),
        sa.UniqueConstraint("name"),
    )

    op.create_table(
        "buses",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(20), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("eta_minutes", sa.Integer(), nullable=True),
        sa.Column(
            "route_id", sa.Integer(), sa.ForeignKey("routes.id", ondelete="CASCADE"), nullable=False
        ),
        sa.UniqueConstraint("code"),
        sa.UniqueConstraint("route_id"),
    )

    op.create_table(
        "route_stops",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "route_id", sa.Integer(), sa.ForeignKey("routes.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column(
            "stop_id", sa.Integer(), sa.ForeignKey("stops.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.UniqueConstraint("route_id", "position", name="uq_route_stops_route_position"),
    )
    op.create_index("ix_route_stops_stop_id", "route_stops", ["stop_id"])


def downgrade():
    """Drop the transit tables in reverse dependency order."""
    op.drop_index("ix_route_stops_stop_id", table_name="route_stops")
    op.drop_table("route_stops")
    op.drop_table("buses")
    op.drop_table("routes")
    op.drop_index("ix_stops_name_normalized", table_name="stops")
    op.drop_table("stops")
