"""Notification model: messages of the inbox of each user."""

from enum import Enum

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Index, Integer, String, false, func

from app.core.constants import (
    NOTIFICATION_MESSAGE_LENGTH,
    NOTIFICATION_TITLE_LENGTH,
    NOTIFICATION_TYPE_LENGTH,
)
from app.core.database import Base


class NotificationType(str, Enum):
    """Kinds of notifications; the values are the ones that the frontend uses.

    SYSTEM notifications always arrive; each other kind depends on one preference.
    """

    BUS = "bus"
    SERVICE = "service"
    FAVORITE = "favorite"
    STOP = "stop"
    OPERATIONAL = "operational"
    SYSTEM = "system"


class Notification(Base):
    """A message in the inbox of a user.

    @ivar id: notification identifier.
    @ivar user_id: owner of the notification; it is deleted with the user.
    @ivar type: value of NotificationType.
    @ivar title: short title.
    @ivar message: text of the notification.
    @ivar read: whether the user already saw it.
    @ivar created_at: date and time when it was created.
    """

    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notifications_user_id_created_at", "user_id", "created_at"),)

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    type = Column(String(NOTIFICATION_TYPE_LENGTH), nullable=False)
    title = Column(String(NOTIFICATION_TITLE_LENGTH), nullable=False)
    message = Column(String(NOTIFICATION_MESSAGE_LENGTH), nullable=False)
    read = Column(Boolean, nullable=False, default=False, server_default=false())
    created_at = Column(DateTime, nullable=False, server_default=func.now())
