"""Dependencies shared by the routers: services of the request and current session."""

from typing import Optional

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.exceptions import UnauthorizedException
from app.services.auth_service import AuthenticatedSession, AuthService
from app.services.notification_service import NotificationService
from app.services.favorite_service import FavoriteService
from app.services.recent_service import RecentService
from app.services.user_service import UserService

bearer_scheme = HTTPBearer(auto_error=False, description="Token de acceso que devuelve el login")


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    """Build the authentication service for the current request.

    @param db: database session of the request.
    @type db: Session
    @return: service bound to the request session.
    @rtype: AuthService
    """
    return AuthService(db)


def get_user_service(db: Session = Depends(get_db)) -> UserService:
    """Build the user service for the current request.

    @param db: database session of the request.
    @type db: Session
    @return: service bound to the request session.
    @rtype: UserService
    """
    return UserService(db)


def get_notification_service(db: Session = Depends(get_db)) -> NotificationService:
    """Build the notification service for the current request.

    @param db: database session of the request.
    @type db: Session
    @return: service bound to the request session.
    @rtype: NotificationService
    """
    return NotificationService(db)


def get_favorite_service(db: Session = Depends(get_db)) -> FavoriteService:
    """Build the favorite service for the current request.

    @param db: database session of the request.
    @type db: Session
    @return: service bound to the request session.
    @rtype: FavoriteService
    """
    return FavoriteService(db)


def get_recent_service(db: Session = Depends(get_db)) -> RecentService:
    """Build the recent trip service for the current request.

    @param db: database session of the request.
    @type db: Session
    @return: service bound to the request session.
    @rtype: RecentService
    """
    return RecentService(db)


def get_current_session(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    service: AuthService = Depends(get_auth_service),
) -> AuthenticatedSession:
    """Protect an endpoint: only requests with a valid access token get through.

    Every endpoint that needs a signed in user, like the profile, the favorites,
    the recents or the notifications, receives this dependency.

    @param credentials: token of the "Authorization: Bearer" header, or None if it is missing.
    @type credentials: Optional[HTTPAuthorizationCredentials]
    @param service: authentication service of the request.
    @type service: AuthService
    @return: the user of the token and the data needed to close the session.
    @rtype: AuthenticatedSession
    @raise UnauthorizedException: if the header is missing (401) or the token is not valid (401).
    """
    if credentials is None:
        raise UnauthorizedException(AuthService.LOGIN_REQUIRED_MESSAGE)
    return service.authenticate(credentials.credentials)
