"""Notification preference repository: database access for the notification_preferences table."""

from typing import Optional

from sqlalchemy.orm import Session

from app.models.notification_preference import NotificationPreference


class NotificationPreferenceRepository:
    """Read and write the notification preferences of the users.

    @ivar db: database session used by every query.
    """

    def __init__(self, db: Session) -> None:
        """Create the repository over a database session.

        @param db: open database session.
        @type db: Session
        """
        self.db = db

    def get(self, user_id: int) -> Optional[NotificationPreference]:
        """Find the preferences of a user.

        @param user_id: identifier of the user.
        @type user_id: int
        @return: the saved preferences, or None if the user never changed them.
        @rtype: Optional[NotificationPreference]
        """
        return self.db.get(NotificationPreference, user_id)

    def save(self, preference: NotificationPreference) -> NotificationPreference:
        """Insert or replace the preferences of a user and confirm the transaction.

        @param preference: preferences with the user_id of their owner.
        @type preference: NotificationPreference
        @return: the saved preferences.
        @rtype: NotificationPreference
        """
        saved = self.db.merge(preference)
        self.db.commit()
        return saved
