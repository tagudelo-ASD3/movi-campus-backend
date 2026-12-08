"""Notification endpoints: preferences of the signed in user."""

from fastapi import APIRouter, Depends

from app.routers.dependencies import get_current_session, get_notification_service
from app.schemas.notification import NotificationPreferences
from app.services.auth_service import AuthenticatedSession
from app.services.notification_service import NotificationService

router = APIRouter(prefix="/notifications", tags=["Notificaciones"])


@router.get("/preferences", response_model=NotificationPreferences)
def get_preferences(
    session: AuthenticatedSession = Depends(get_current_session),
    service: NotificationService = Depends(get_notification_service),
) -> NotificationPreferences:
    """Return which kinds of notifications the signed in user receives.

    @param session: session of the token sent in the Authorization header.
    @type session: AuthenticatedSession
    @param service: notification service of the request.
    @type service: NotificationService
    @return: the five switches; a user that never saved them gets the defaults.
    @rtype: NotificationPreferences
    @raise UnauthorizedException: if the token is missing or not valid (401).
    """
    return service.get_preferences(session.user.id)


@router.put("/preferences", response_model=NotificationPreferences)
def update_preferences(
    data: NotificationPreferences,
    session: AuthenticatedSession = Depends(get_current_session),
    service: NotificationService = Depends(get_notification_service),
) -> NotificationPreferences:
    """Save which kinds of notifications the signed in user receives.

    @param data: the five switches, all required.
    @type data: NotificationPreferences
    @param session: session of the token sent in the Authorization header.
    @type session: AuthenticatedSession
    @param service: notification service of the request.
    @type service: NotificationService
    @return: the saved switches.
    @rtype: NotificationPreferences
    @raise UnauthorizedException: if the token is missing or not valid (401).
    """
    return service.update_preferences(session.user.id, data)
