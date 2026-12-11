"""Favorite repository: database access for the favorites table."""

from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.favorite import Favorite


class FavoriteRepository:
    """Read and write the favorite trips of the users.

    @ivar db: database session used by every query.
    """

    def __init__(self, db: Session) -> None:
        """Create the repository over a database session.

        @param db: open database session.
        @type db: Session
        """
        self.db = db

    def list_by_user(self, user_id: int) -> List[Favorite]:
        """List the favorites of a user, from the newest to the oldest.

        @param user_id: identifier of the owner.
        @type user_id: int
        @return: favorites with their origin and destination stops.
        @rtype: List[Favorite]
        """
        return self.db.query(Favorite).filter(Favorite.user_id == user_id).order_by(Favorite.id.desc()).all()

    def count_by_user(self, user_id: int) -> int:
        """Count the favorites of a user.

        @param user_id: identifier of the owner.
        @type user_id: int
        @return: how many favorites the user has.
        @rtype: int
        """
        return self.db.query(Favorite).filter(Favorite.user_id == user_id).count()

    def find(self, user_id: int, origin_id: int, destination_id: int) -> Optional[Favorite]:
        """Find the favorite of a user for one origin and destination.

        @param user_id: identifier of the owner.
        @type user_id: int
        @param origin_id: identifier of the origin stop.
        @type origin_id: int
        @param destination_id: identifier of the destination stop.
        @type destination_id: int
        @return: the favorite, or None if the user did not save that trip.
        @rtype: Optional[Favorite]
        """
        return (
            self.db.query(Favorite)
            .filter(
                Favorite.user_id == user_id,
                Favorite.origin_stop_id == origin_id,
                Favorite.destination_stop_id == destination_id,
            )
            .first()
        )

    def get_for_user(self, favorite_id: int, user_id: int) -> Optional[Favorite]:
        """Find a favorite by id only if it belongs to the user.

        @param favorite_id: identifier of the favorite.
        @type favorite_id: int
        @param user_id: identifier of the owner.
        @type user_id: int
        @return: the favorite, or None if it does not exist or belongs to someone else.
        @rtype: Optional[Favorite]
        """
        return self.db.query(Favorite).filter(Favorite.id == favorite_id, Favorite.user_id == user_id).first()

    def create(self, favorite: Favorite) -> Favorite:
        """Save a new favorite and confirm the transaction.

        @param favorite: favorite to save.
        @type favorite: Favorite
        @return: the saved favorite with its id, date and stops.
        @rtype: Favorite
        """
        self.db.add(favorite)
        self.db.commit()
        self.db.refresh(favorite)
        return favorite

    def delete(self, favorite: Favorite) -> None:
        """Delete a favorite and confirm the transaction.

        @param favorite: favorite to delete.
        @type favorite: Favorite
        """
        self.db.delete(favorite)
        self.db.commit()
