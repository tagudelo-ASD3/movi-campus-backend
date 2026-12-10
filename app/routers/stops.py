"""Stop endpoints: search stops by name and by distance."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from fastapi.exceptions import RequestValidationError
from sqlalchemy.orm import Session

from app.core.constants import MAX_NAME_LENGTH
from app.core.database import get_db
from app.schemas.stop import StopSearchResponse
from app.services.stop_service import StopService

router = APIRouter(prefix="/stops", tags=["Paradas"])


def get_stop_service(db: Session = Depends(get_db)) -> StopService:
    """Build the stop service for the current request.

    @param db: database session of the request.
    @type db: Session
    @return: service bound to the request session.
    @rtype: StopService
    """
    return StopService(db)


def require_both_coordinates(latitude: Optional[float], longitude: Optional[float]) -> None:
    """Check that the latitude and the longitude are sent together or not sent at all.

    @param latitude: latitude received in the query string, if any.
    @type latitude: Optional[float]
    @param longitude: longitude received in the query string, if any.
    @type longitude: Optional[float]
    @raise RequestValidationError: if only one of them is present; the error is about the
        missing one and is answered as a standard 422.
    """
    if (latitude is None) != (longitude is None):
        missing = "longitude" if longitude is None else "latitude"
        raise RequestValidationError(
            [{"type": "missing", "loc": ("query", missing), "msg": "Field required", "input": None}]
        )


@router.get("", response_model=List[StopSearchResponse])
def search_stops(
    search: Optional[str] = Query(default=None, max_length=MAX_NAME_LENGTH),
    latitude: Optional[float] = Query(default=None, ge=-90, le=90),
    longitude: Optional[float] = Query(default=None, ge=-180, le=180),
    service: StopService = Depends(get_stop_service),
) -> List[StopSearchResponse]:
    """Search stops by name and, if the coordinates are sent, order them by distance.

    @param search: text to look for in the name; accents and capital letters do not matter.
    @type search: Optional[str]
    @param latitude: latitude of the point to measure the distance from (-90 to 90).
    @type latitude: Optional[float]
    @param longitude: longitude of the point to measure the distance from (-180 to 180).
    @type longitude: Optional[float]
    @param service: stop service of the request.
    @type service: StopService
    @return: the stops found with the routes that pass through each one.
    @rtype: List[StopSearchResponse]
    @raise RequestValidationError: if only one of the two coordinates is sent (422).
    """
    require_both_coordinates(latitude, longitude)
    return service.search_stops(search, latitude, longitude)
