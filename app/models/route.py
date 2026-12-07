"""Route model: a bus line with its schedule, ..."""
from sqlalchemy import JSON, Column, Integer, String
from sqlalchemy.orm import relationship

from app.core.database import Base


class Route(Base):
    """A bus route. It has ordered stops (``RouteStop``) and exactly one bus."""

    __tablename__ = "routes"

    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False, unique=True)
    color = Column(String(20), nullable=False)
    schedule = Column(JSON, nullable=False)

    stop_links = relationship(
        "RouteStop",
        back_populates="route",
        order_by="RouteStop.position",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    bus = relationship(
        "Bus",
        back_populates="route",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    @property
    def stops(self):
        """Stops of the route, already sorted by position.

        @return: ordered stops.
        @rtype: list[Stop]
        """
        return [link.stop for link in self.stop_links]
        