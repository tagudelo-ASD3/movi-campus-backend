"""Notification service: business rules for the notification preferences."""

from sqlalchemy.orm import Session

from app.models.notification_preference import NotificationPreference
from app.repositories.notification_preference_repository import NotificationPreferenceRepository
from app.schemas.notification import NotificationPreferences


class NotificationService:
    """Business rules for the notifications of the users.

    DEFAULT_PREFERENCES are the values of a user that never changed them:
    every kind is on except the operational notices.

    @ivar db: database session of the request.
    @ivar preferences: repository of the notification preferences.
    """

    DEFAULT_PREFERENCES = NotificationPreferences(
        bus=True, service_changes=True, favorites=True, stops=True, operational=False
    )

    def __init__(self, db: Session) -> None:
        """Create the service over a database session.

        @param db: open database session.
        @type db: Session
        """
        self.db = db
        self.preferences = NotificationPreferenceRepository(db)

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
