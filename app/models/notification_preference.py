"""Notification preference model: which kinds of notifications each user wants to receive."""

from sqlalchemy import Boolean, Column, ForeignKey, Integer

from app.core.database import Base


class NotificationPreference(Base):
    """Notification switches of one user; a user without a row has the default values.

    @ivar user_id: owner of the preferences; the row is deleted with the user.
    @ivar bus: alerts about the bus of the route that the user follows.
    @ivar service_changes: detours, delays and other changes of the service.
    @ivar favorites: news about the favorite routes.
    @ivar stops: alerts when the user is near a stop.
    @ivar operational: operational notices like incidents.
    """

    __tablename__ = "notification_preferences"

    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    bus = Column(Boolean, nullable=False)
    service_changes = Column(Boolean, nullable=False)
    favorites = Column(Boolean, nullable=False)
    stops = Column(Boolean, nullable=False)
    operational = Column(Boolean, nullable=False)
