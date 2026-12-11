"""Recent service: business rules for the trips that a user searched lately."""

from typing import List

from sqlalchemy.orm import Session

from app.core.constants import MAX_RECENTS
from app.models.recent import Recent
from app.repositories.recent_repository import RecentRepository
from app.schemas.trip import TripRequest
from app.services.stop_service import StopService


class RecentService:
    """Business rules for the recent trips.

    @ivar db: database session of the request.
    @ivar recents: repository of the recent trips.
    @ivar stops: service used to check that the stops exist.
    """

    def __init__(self, db: Session) -> None:
        """Create the service over a database session.

        @param db: open database session.
        @type db: Session
        """
        self.db = db
        self.recents = RecentRepository(db)
        self.stops = StopService(db)

    def list_recents(self, user_id: int) -> List[Recent]:
        """List the newest searches of a user.

        @param user_id: identifier of the user.
        @type user_id: int
        @return: at most MAX_RECENTS trips, from the newest to the oldest.
        @rtype: List[Recent]
        """
        return self.recents.list_by_user(user_id, MAX_RECENTS)

    def record_recent(self, user_id: int, data: TripRequest) -> Recent:
        """Save a search as the newest recent trip of the user.

        @param user_id: identifier of the user.
        @type user_id: int
        @param data: origin and destination of the trip, already different.
        @type data: TripRequest
        @return: the saved search.
        @rtype: Recent
        @raise NotFoundException: if one of the stops does not exist (404).
        """
        self.stops.get_stop(data.origin_id)
        self.stops.get_stop(data.destination_id)
        recent = Recent(user_id=user_id, origin_stop_id=data.origin_id, destination_stop_id=data.destination_id)
        return self.recents.record(recent, MAX_RECENTS)
