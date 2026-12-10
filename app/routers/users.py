"""User endpoints: profile of the signed in user."""

from fastapi import APIRouter, Depends

from app.models.user import User
from app.routers.dependencies import get_current_session, get_user_service
from app.schemas.user import UserResponse, UserUpdate
from app.services.auth_service import AuthenticatedSession
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["Usuarios"])


@router.get("/me", response_model=UserResponse)
def get_profile(session: AuthenticatedSession = Depends(get_current_session)) -> User:
    """Return the profile of the signed in user.

    @param session: session of the token sent in the Authorization header.
    @type session: AuthenticatedSession
    @return: the signed in user; response_model UserResponse keeps only its public data.
    @rtype: User
    @raise UnauthorizedException: if the token is missing or not valid (401).
    """
    return session.user


@router.put("/me", response_model=UserResponse)
def update_profile(
    data: UserUpdate,
    session: AuthenticatedSession = Depends(get_current_session),
    service: UserService = Depends(get_user_service),
) -> User:
    """Change the name and the email of the signed in user.

    @param data: new name and email.
    @type data: UserUpdate
    @param session: session of the token sent in the Authorization header.
    @type session: AuthenticatedSession
    @param service: user service of the request.
    @type service: UserService
    @return: the updated user.
    @rtype: User
    @raise UnauthorizedException: if the token is missing or not valid (401).
    @raise ConflictException: if another account already uses the new email (409).
    """
    return service.update_profile(session.user, data)
