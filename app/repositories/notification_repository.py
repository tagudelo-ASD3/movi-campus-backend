"""Notification repository: database access for the notifications table."""

from typing import List

from sqlalchemy.orm import Session

from app.models.notification import Notification


class NotificationRepository:
    """Read and write the notifications of the users.

    @ivar db: database session used by every query.
    """

    def __init__(self, db: Session) -> None:
        """Create the repository over a database session.

        @param db: open database session.
        @type db: Session
        """
        self.db = db

    def create(self, notification: Notification) -> Notification:
        """Save a new notification and confirm the transaction.

        @param notification: notification to save.
        @type notification: Notification
        @return: the saved notification with its id and creation date.
        @rtype: Notification
        """
        self.db.add(notification)
        self.db.commit()
        self.db.refresh(notification)
        return notification

    def list_recent(self, user_id: int, limit: int) -> List[Notification]:
        """List the newest notifications of a user, from the newest to the oldest.

        The id breaks the ties of notifications created in the same second.

        @param user_id: identifier of the owner.
        @type user_id: int
        @param limit: most notifications returned.
        @type limit: int
        @return: notifications of the user.
        @rtype: List[Notification]
        """
        return (
            self.db.query(Notification)
            .filter(Notification.user_id == user_id)
            .order_by(Notification.created_at.desc(), Notification.id.desc())
            .limit(limit)
            .all()
        )

    def mark_all_read(self, user_id: int) -> int:
        """Mark every unread notification of a user as read and confirm the transaction.

        @param user_id: identifier of the owner.
        @type user_id: int
        @return: how many notifications changed.
        @rtype: int
        """
        changed = (
            self.db.query(Notification)
            .filter(Notification.user_id == user_id, Notification.read.is_(False))
            .update({Notification.read: True}, synchronize_session=False)
        )
        self.db.commit()
        return changed
