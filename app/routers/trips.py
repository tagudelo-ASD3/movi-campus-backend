"""Trip endpoints: plan a trip from an origin stop to a destination stop."""

from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.trip import TripOptionResponse
from app.services.trip_service import TripService

router = APIRouter(prefix="/trips", tags=["Viajes"])


def get_trip_service(db: Session = Depends(get_db)) -> TripService:
    """Build the trip service for the current request.

    @param db: database session of the request.
    @type db: Session
    @return: service bound to the request session.
    @rtype: TripService
    """
    return TripService(db)


@router.get("/plan", response_model=List[TripOptionResponse])
def plan_trip(
    origin_id: int = Query(gt=0),
    destination_id: int = Query(gt=0),
    service: TripService = Depends(get_trip_service),
) -> List[TripOptionResponse]:
    """Plan a trip: routes that go from the origin to the destination, with the step by step.

    @param origin_id: identifier of the origin stop.
    @type origin_id: int
    @param destination_id: identifier of the destination stop.
    @type destination_id: int
    @param service: trip service of the request.
    @type service: TripService
    @return: the options with the fewest stops first; empty if no route fits.
    @rtype: List[TripOptionResponse]
    """
    return service.plan_trip(origin_id, destination_id)
