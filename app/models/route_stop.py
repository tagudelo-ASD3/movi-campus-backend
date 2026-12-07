"""RouteStop model: link between a route and a stop, ..."""
from sqlalchemy import Column, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import relationship

from app.core.database import Base


class RouteStop(Base):
    """Association between ``Route`` and ``Stop`` that stores the stop position."""

    __tablename__ = "route_stops"
    __table_args__ = (
        UniqueConstraint("route_id", "position", name="uq_route_stops_route_position"),
    )

    id = Column(Integer, primary_key=True)
    route_id = Column(Integer, ForeignKey("routes.id", ondelete="CASCADE"), nullable=False)
    stop_id = Column(
        Integer, ForeignKey("stops.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position = Column(Integer, nullable=False)

    route = relationship("Route", back_populates="stop_links")
    stop = relationship("Stop", back_populates="route_links")
    