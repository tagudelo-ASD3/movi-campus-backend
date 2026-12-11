"""Stop service: business rules for searching stops by name and by distance."""

from typing import List, Optional

from sqlalchemy.orm import Session

from app.exceptions import NotFoundException
from app.models.stop import Stop
from app.repositories.stop_repository import StopRepository
from app.schemas.stop import StopSearchResponse
from app.utils.geo import haversine_meters
from app.utils.text import normalize_text


class StopService:
    """Business rules for the stops.

    @ivar db: database session of the request.
    @ivar stops: repository used to read stops.
    """

    STOP_NOT_FOUND_MESSAGE = "La parada no existe"

    def __init__(self, db: Session) -> None:
        """Create the service over a database session.

        @param db: open database session.
        @type db: Session
        """
        self.db = db
        self.stops = StopRepository(db)

    def get_stop(self, stop_id: int) -> Stop:
        """Find a stop that must exist.

        @param stop_id: identifier of the stop.
        @type stop_id: int
        @return: the stop.
        @rtype: Stop
        @raise NotFoundException: if the stop does not exist (404).
        """
        stop = self.stops.get(stop_id)
        if stop is None:
            raise NotFoundException(self.STOP_NOT_FOUND_MESSAGE)
        return stop

    def search_stops(
        self,
        search: Optional[str],
        latitude: Optional[float],
        longitude: Optional[float],
    ) -> List[StopSearchResponse]:
        """Search stops by name and, optionally, sort them by distance to a point.

        The text is compared without accents and without capital letters. A missing or
        blank text finds every stop. Without coordinates the stops come ordered by name;
        with both coordinates they come ordered from the nearest to the farthest, and each
        one has its distance in meters.

        @param search: text to look for in the name of the stops.
        @type search: Optional[str]
        @param latitude: latitude of the point to measure the distance from.
        @type latitude: Optional[float]
        @param longitude: longitude of the point to measure the distance from.
        @type longitude: Optional[float]
        @return: the stops found with their routes; empty if none matches.
        @rtype: List[StopSearchResponse]
        """
        text = normalize_text(search) if search is not None else ""
        stops = self.stops.search_by_name(text)
        found = [StopSearchResponse.model_validate(stop) for stop in stops]
        if latitude is None or longitude is None:
            return found

        measured = [
            (haversine_meters(latitude, longitude, stop.latitude, stop.longitude), stop)
            for stop in found
        ]
        measured.sort(key=lambda pair: pair[0])
        return [
            stop.model_copy(update={"distance_meters": round(meters)})
            for meters, stop in measured
        ]
