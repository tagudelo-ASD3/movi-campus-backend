"""Recent model: a trip that a user searched lately."""

from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, func
from sqlalchemy.orm import relationship

from app.core.database import Base


class Recent(Base):
    """A trip that a user searched; searching it again moves it to the top.

    @ivar id: identifier; a newer search gets a higher id.
    @ivar user_id: owner of the search; it is deleted with the user.
    @ivar origin_stop_id: stop where the trip starts.
    @ivar destination_stop_id: stop where the trip ends.
    @ivar saved_at: date and time of the search.
    """

    __tablename__ = "recents"
    __table_args__ = (Index("ix_recents_user_id_id", "user_id", "id"),)

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    origin_stop_id = Column(Integer, ForeignKey("stops.id", ondelete="CASCADE"), nullable=False)
    destination_stop_id = Column(Integer, ForeignKey("stops.id", ondelete="CASCADE"), nullable=False)
    saved_at = Column(DateTime, nullable=False, server_default=func.now())

    origin = relationship("Stop", foreign_keys=[origin_stop_id], lazy="joined")
    destination = relationship("Stop", foreign_keys=[destination_stop_id], lazy="joined")
