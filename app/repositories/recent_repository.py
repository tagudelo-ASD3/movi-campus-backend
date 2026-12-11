"""Recent repository: database access for the recents table."""

from typing import List

from sqlalchemy.orm import Session

from app.models.recent import Recent


class RecentRepository:
    """Read and write the recent trips of the users.

    @ivar db: database session used by every query.
    """

    def __init__(self, db: Session) -> None:
        """Create the repository over a database session.

        @param db: open database session.
        @type db: Session
        """
        self.db = db

    def list_by_user(self, user_id: int, limit: int) -> List[Recent]:
        """List the newest searches of a user, from the newest to the oldest.

        @param user_id: identifier of the owner.
        @type user_id: int
        @param limit: most trips returned.
        @type limit: int
        @return: recent trips with their origin and destination stops.
        @rtype: List[Recent]
        """
        return (
            self.db.query(Recent)
            .filter(Recent.user_id == user_id)
            .order_by(Recent.id.desc())
            .limit(limit)
            .all()
        )

    def record(self, recent: Recent, keep: int) -> Recent:
        """Save a search as the newest one of the user and confirm the transaction.

        An older search of the same trip is replaced, so each trip appears once,
        and only the newest ``keep`` searches of the user are kept.

        @param recent: search to save, with its user, origin and destination.
        @type recent: Recent
        @param keep: how many searches the user keeps.
        @type keep: int
        @return: the saved search with its id, date and stops.
        @rtype: Recent
        """
        self.db.query(Recent).filter(
            Recent.user_id == recent.user_id,
            Recent.origin_stop_id == recent.origin_stop_id,
            Recent.destination_stop_id == recent.destination_stop_id,
        ).delete(synchronize_session=False)
        self.db.add(recent)
        self.db.flush()

        kept_ids = [
            row.id
            for row in self.db.query(Recent.id)
            .filter(Recent.user_id == recent.user_id)
            .order_by(Recent.id.desc())
            .limit(keep)
        ]
        self.db.query(Recent).filter(Recent.user_id == recent.user_id, Recent.id.notin_(kept_ids)).delete(
            synchronize_session=False
        )

        self.db.commit()
        self.db.refresh(recent)
        return recent
