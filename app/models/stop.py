"""Stop model: a physical bus stop with its coordinates."""
from sqlalchemy import Column, Float, Integer, String
from sqlalchemy.orm import relationship, validates

from app.core.database import Base
from app.utils.text import normalize_text


class Stop(Base):
    """A bus stop. It can belong to several routes through ``RouteStop``."""

    __tablename__ = "stops"

    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False)
    name_normalized = Column(String(120), nullable=False, unique=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)

    route_links = relationship(
        "RouteStop",
        back_populates="stop",
        passive_deletes=True,
        order_by="RouteStop.route_id",
    )

    @property
    def routes(self):
        """Routes that pass through this stop, without duplicates.

        @return: unique routes linked to the stop.
        @rtype: list[Route]
        """
        return list(dict.fromkeys(link.route for link in self.route_links))

    @validates("name")
    def _sync_normalized_name(self, key, value):
        """Keep ``name_normalized`` in sync every time the name is set.

        @param key: name of the validated attribute.
        @type key: str
        @param value: new stop name.
        @type value: str
        @return: the same name, unchanged.
        @rtype: str
        """
        self.name_normalized = normalize_text(value)
        return value
