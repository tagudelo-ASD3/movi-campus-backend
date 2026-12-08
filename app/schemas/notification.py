"""Notification schemas: the switches of each kind of notification and the inbox items."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, StrictBool

from app.models.notification import NotificationType


class NotificationPreferences(BaseModel):
    """Kinds of notifications that the user wants to receive.

    The values must be JSON booleans; texts like "true" or numbers are rejected.
    In the PUT every field is required.

    @ivar bus: alerts about the bus of the route that the user follows.
    @ivar service_changes: detours, delays and other changes of the service.
    @ivar favorites: news about the favorite routes.
    @ivar stops: alerts when the user is near a stop.
    @ivar operational: operational notices like incidents.
    """

    model_config = ConfigDict(from_attributes=True)

    bus: StrictBool
    service_changes: StrictBool
    favorites: StrictBool
    stops: StrictBool
    operational: StrictBool


class NotificationResponse(BaseModel):
    """A notification of the inbox.

    @ivar id: notification identifier.
    @ivar type: kind of notification: bus, service, favorite, stop, operational or system.
    @ivar title: short title.
    @ivar message: text of the notification.
    @ivar read: whether the user already saw it.
    @ivar created_at: date and time when it was created.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    type: NotificationType
    title: str
    message: str
    read: bool
    created_at: datetime
