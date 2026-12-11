"""Favorite endpoints: favorite trips of the signed in user."""

from typing import List

from fastapi import APIRouter, Depends, Path, Response, status

from app.models.favorite import Favorite
from app.routers.dependencies import get_current_session, get_favorite_service
from app.schemas.trip import SavedTripResponse, TripRequest
from app.services.auth_service import AuthenticatedSession
from app.services.favorite_service import FavoriteService

router = APIRouter(prefix="/favorites", tags=["Favoritos"])


@router.get("", response_model=List[SavedTripResponse])
def list_favorites(
    session: AuthenticatedSession = Depends(get_current_session),
    service: FavoriteService = Depends(get_favorite_service),
) -> List[Favorite]:
    """List the favorite trips of the signed in user.

    @param session: session of the token sent in the Authorization header.
    @type session: AuthenticatedSession
    @param service: favorite service of the request.
    @type service: FavoriteService
    @return: favorites from the newest to the oldest.
    @rtype: List[Favorite]
    @raise UnauthorizedException: if the token is missing or not valid (401).
    """
    return service.list_favorites(session.user.id)


@router.post("", response_model=SavedTripResponse, status_code=status.HTTP_201_CREATED)
def add_favorite(
    data: TripRequest,
    session: AuthenticatedSession = Depends(get_current_session),
    service: FavoriteService = Depends(get_favorite_service),
) -> Favorite:
    """Save a trip as favorite of the signed in user.

    @param data: origin and destination of the trip.
    @type data: TripRequest
    @param session: session of the token sent in the Authorization header.
    @type session: AuthenticatedSession
    @param service: favorite service of the request.
    @type service: FavoriteService
    @return: the new favorite.
    @rtype: Favorite
    @raise UnauthorizedException: if the token is missing or not valid (401).
    @raise NotFoundException: if a stop does not exist (404).
    @raise ConflictException: if the trip is already a favorite (409).
    @raise BadRequestException: if the user has the most favorites allowed (400).
    """
    return service.add_favorite(session.user.id, data)


@router.delete("/{favorite_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_favorite(
    favorite_id: int = Path(gt=0),
    session: AuthenticatedSession = Depends(get_current_session),
    service: FavoriteService = Depends(get_favorite_service),
) -> Response:
    """Delete a favorite trip of the signed in user.

    @param favorite_id: identifier of the favorite.
    @type favorite_id: int
    @param session: session of the token sent in the Authorization header.
    @type session: AuthenticatedSession
    @param service: favorite service of the request.
    @type service: FavoriteService
    @return: empty 204 response.
    @rtype: Response
    @raise UnauthorizedException: if the token is missing or not valid (401).
    @raise NotFoundException: if the favorite does not exist or is not of the user (404).
    """
    service.remove_favorite(session.user.id, favorite_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
