"""Recent endpoints: trips that the signed in user searched lately."""

from typing import List

from fastapi import APIRouter, Depends, status

from app.models.recent import Recent
from app.routers.dependencies import get_current_session, get_recent_service
from app.schemas.trip import SavedTripResponse, TripRequest
from app.services.auth_service import AuthenticatedSession
from app.services.recent_service import RecentService

router = APIRouter(prefix="/recents", tags=["Recientes"])


@router.get("", response_model=List[SavedTripResponse])
def list_recents(
    session: AuthenticatedSession = Depends(get_current_session),
    service: RecentService = Depends(get_recent_service),
) -> List[Recent]:
    """List the latest trips searched by the signed in user.

    @param session: session of the token sent in the Authorization header.
    @type session: AuthenticatedSession
    @param service: recent trip service of the request.
    @type service: RecentService
    @return: the newest searches first, each trip once.
    @rtype: List[Recent]
    @raise UnauthorizedException: if the token is missing or not valid (401).
    """
    return service.list_recents(session.user.id)


@router.post("", response_model=SavedTripResponse, status_code=status.HTTP_201_CREATED)
def record_recent(
    data: TripRequest,
    session: AuthenticatedSession = Depends(get_current_session),
    service: RecentService = Depends(get_recent_service),
) -> Recent:
    """Save a trip searched by the signed in user as the newest recent trip.

    @param data: origin and destination of the trip.
    @type data: TripRequest
    @param session: session of the token sent in the Authorization header.
    @type session: AuthenticatedSession
    @param service: recent trip service of the request.
    @type service: RecentService
    @return: the saved search.
    @rtype: Recent
    @raise UnauthorizedException: if the token is missing or not valid (401).
    @raise NotFoundException: if a stop does not exist (404).
    """
    return service.record_recent(session.user.id, data)
