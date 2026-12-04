"""Bus model: the vehicle assigned to a route, ..."""
from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.core.database import Base


class Bus(Base):
    """A bus. The unique ``route_id`` guarantees one bus per route."""

    __tablename__ = "buses"

    id = Column(Integer, primary_key=True)
    code = Column(String(20), nullable=False, unique=True)
    status = Column(String(30), nullable=False)
    eta_minutes = Column(Integer, nullable=True)
    route_id = Column(Integer, ForeignKey("routes.id"), nullable=False, unique=True)

    route_id = Column(
        Integer, ForeignKey("routes.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    