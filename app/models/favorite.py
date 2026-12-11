"""Favorite model: a trip that a user saved to find it fast."""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, UniqueConstraint, func
from sqlalchemy.orm import relationship

from app.core.database import Base


class Favorite(Base):
    """A trip that a user marked as favorite; each user saves a trip once.

    @ivar id: favorite identifier.
    @ivar user_id: owner of the favorite; it is deleted with the user.
    @ivar origin_stop_id: stop where the trip starts.
    @ivar destination_stop_id: stop where the trip ends.
    @ivar saved_at: date and time when the user saved it.
    """

    __tablename__ = "favorites"
    __table_args__ = (
        UniqueConstraint("user_id", "origin_stop_id", "destination_stop_id", name="uq_favorites_user_trip"),
    )

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    origin_stop_id = Column(Integer, ForeignKey("stops.id", ondelete="CASCADE"), nullable=False)
    destination_stop_id = Column(Integer, ForeignKey("stops.id", ondelete="CASCADE"), nullable=False)
    saved_at = Column(DateTime, nullable=False, server_default=func.now())

    origin = relationship("Stop", foreign_keys=[origin_stop_id], lazy="joined")
    destination = relationship("Stop", foreign_keys=[destination_stop_id], lazy="joined")
