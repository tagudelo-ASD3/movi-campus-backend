"""Notification service: business rules for the notification preferences and the inbox."""

from typing import List, Optional

from sqlalchemy.orm import Session

from app.core.constants import (
    MAX_NOTIFICATIONS_LISTED,
    NOTIFICATION_MESSAGE_LENGTH,
    NOTIFICATION_TITLE_LENGTH,
)
from app.models.notification import Notification, NotificationType
from app.models.notification_preference import NotificationPreference
from app.repositories.notification_preference_repository import NotificationPreferenceRepository
from app.repositories.notification_repository import NotificationRepository
from app.schemas.notification import NotificationPreferences


class NotificationService:
    """Business rules for the notifications of the users.

    DEFAULT_PREFERENCES are the values of a user that never changed them:
    every kind is on except the operational notices. PREFERENCE_BY_TYPE says
    which switch allows each kind; SYSTEM has none because it always arrives.

    @ivar db: database session of the request.
    @ivar preferences: repository of the notification preferences.
    @ivar notifications: repository of the inbox.
    """

    DEFAULT_PREFERENCES = NotificationPreferences(
        bus=True, service_changes=True, favorites=True, stops=True, operational=False
    )
    PREFERENCE_BY_TYPE = {
        NotificationType.BUS: "bus",
        NotificationType.SERVICE: "service_changes",
        NotificationType.FAVORITE: "favorites",
        NotificationType.STOP: "stops",
        NotificationType.OPERATIONAL: "operational",
    }

    def __init__(self, db: Session) -> None:
        """Create the service over a database session.

        @param db: open database session.
        @type db: Session
        """
        self.db = db
        self.preferences = NotificationPreferenceRepository(db)
        self.notifications = NotificationRepository(db)

    def get_preferences(self, user_id: int) -> NotificationPreferences:
        """Return the notification preferences of a user.

        @param user_id: identifier of the user.
        @type user_id: int
        @return: the saved preferences, or DEFAULT_PREFERENCES if there are none.
        @rtype: NotificationPreferences
        """
        saved = self.preferences.get(user_id)
        if saved is None:
            return self.DEFAULT_PREFERENCES.model_copy()
        return NotificationPreferences.model_validate(saved)

    def update_preferences(self, user_id: int, data: NotificationPreferences) -> NotificationPreferences:
        """Save the five switches of a user.

        @param user_id: identifier of the user.
        @type user_id: int
        @param data: new value of every kind of notification.
        @type data: NotificationPreferences
        @return: the saved preferences.
        @rtype: NotificationPreferences
        """
        saved = self.preferences.save(NotificationPreference(user_id=user_id, **data.model_dump()))
        return NotificationPreferences.model_validate(saved)

    def notify(self, user_id: int, kind: NotificationType, title: str, message: str) -> Optional[Notification]:
        """Create a notification only if the user has that kind turned on.

        Other domains, like the bus ETA or the favorites, call this method. The
        title and the message are cut to the size of their columns.

        @param user_id: identifier of the user that receives it.
        @type user_id: int
        @param kind: kind of notification; SYSTEM always arrives.
        @type kind: NotificationType
        @param title: short title.
        @type title: str
        @param message: text of the notification.
        @type message: str
        @return: the created notification, or None if the user turned that kind off.
        @rtype: Optional[Notification]
        """
        preference = self.PREFERENCE_BY_TYPE.get(kind)
        if preference is not None and not getattr(self.get_preferences(user_id), preference):
            return None
        notification = Notification(
            user_id=user_id,
            type=kind.value,
            title=title[:NOTIFICATION_TITLE_LENGTH],
            message=message[:NOTIFICATION_MESSAGE_LENGTH],
            read=False,
        )
        return self.notifications.create(notification)

    def list_notifications(self, user_id: int) -> List[Notification]:
        """List the inbox of a user.

        @param user_id: identifier of the owner.
        @type user_id: int
        @return: at most MAX_NOTIFICATIONS_LISTED notifications, from the newest to the oldest.
        @rtype: List[Notification]
        """
        return self.notifications.list_recent(user_id, MAX_NOTIFICATIONS_LISTED)

    def mark_all_read(self, user_id: int) -> None:
        """Mark every notification of a user as read.

        @param user_id: identifier of the owner.
        @type user_id: int
        """
        self.notifications.mark_all_read(user_id)
