"""Favorite service: business rules for the favorite trips of a user."""

from typing import List

from sqlalchemy.orm import Session

from app.core.constants import MAX_FAVORITES
from app.exceptions import BadRequestException, ConflictException, NotFoundException
from app.models.favorite import Favorite
from app.repositories.favorite_repository import FavoriteRepository
from app.schemas.trip import TripRequest
from app.services.stop_service import StopService


class FavoriteService:
    """Business rules for the favorite trips.

    @ivar db: database session of the request.
    @ivar favorites: repository of the favorites.
    @ivar stops: service used to check that the stops exist.
    """

    FAVORITE_EXISTS_MESSAGE = "Esta ruta ya está en tus favoritos"
    FAVORITE_NOT_FOUND_MESSAGE = "El favorito no existe"
    TOO_MANY_FAVORITES_MESSAGE = f"Puedes guardar máximo {MAX_FAVORITES} favoritos"

    def __init__(self, db: Session) -> None:
        """Create the service over a database session.

        @param db: open database session.
        @type db: Session
        """
        self.db = db
        self.favorites = FavoriteRepository(db)
        self.stops = StopService(db)

    def list_favorites(self, user_id: int) -> List[Favorite]:
        """List the favorites of a user, from the newest to the oldest.

        @param user_id: identifier of the user.
        @type user_id: int
        @return: favorites of the user.
        @rtype: List[Favorite]
        """
        return self.favorites.list_by_user(user_id)

    def add_favorite(self, user_id: int, data: TripRequest) -> Favorite:
        """Save a trip as favorite of the user.

        @param user_id: identifier of the user.
        @type user_id: int
        @param data: origin and destination of the trip, already different.
        @type data: TripRequest
        @return: the new favorite.
        @rtype: Favorite
        @raise NotFoundException: if one of the stops does not exist (404).
        @raise ConflictException: if the trip is already a favorite of the user (409).
        @raise BadRequestException: if the user already has the most favorites allowed (400).
        """
        self.stops.get_stop(data.origin_id)
        self.stops.get_stop(data.destination_id)
        if self.favorites.find(user_id, data.origin_id, data.destination_id) is not None:
            raise ConflictException(self.FAVORITE_EXISTS_MESSAGE)
        if self.favorites.count_by_user(user_id) >= MAX_FAVORITES:
            raise BadRequestException(self.TOO_MANY_FAVORITES_MESSAGE)
        favorite = Favorite(user_id=user_id, origin_stop_id=data.origin_id, destination_stop_id=data.destination_id)
        return self.favorites.create(favorite)

    def remove_favorite(self, user_id: int, favorite_id: int) -> None:
        """Delete a favorite of the user.

        @param user_id: identifier of the user.
        @type user_id: int
        @param favorite_id: identifier of the favorite.
        @type favorite_id: int
        @raise NotFoundException: if the favorite does not exist or belongs to another user (404).
        """
        favorite = self.favorites.get_for_user(favorite_id, user_id)
        if favorite is None:
            raise NotFoundException(self.FAVORITE_NOT_FOUND_MESSAGE)
        self.favorites.delete(favorite)
