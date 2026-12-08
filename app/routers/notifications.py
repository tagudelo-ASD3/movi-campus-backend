"""Notification endpoints: inbox and preferences of the signed in user."""

from typing import List

from fastapi import APIRouter, Depends, Response, status

from app.models.notification import Notification

from app.routers.dependencies import get_current_session, get_notification_service
from app.schemas.notification import NotificationPreferences, NotificationResponse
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


@router.get("", response_model=List[NotificationResponse])
def list_notifications(
    session: AuthenticatedSession = Depends(get_current_session),
    service: NotificationService = Depends(get_notification_service),
) -> List[Notification]:
    """List the inbox of the signed in user.

    @param session: session of the token sent in the Authorization header.
    @type session: AuthenticatedSession
    @param service: notification service of the request.
    @type service: NotificationService
    @return: at most 30 notifications, from the newest to the oldest.
    @rtype: List[Notification]
    @raise UnauthorizedException: if the token is missing or not valid (401).
    """
    return service.list_notifications(session.user.id)


@router.post("/read-all", status_code=status.HTTP_204_NO_CONTENT)
def mark_all_read(
    session: AuthenticatedSession = Depends(get_current_session),
    service: NotificationService = Depends(get_notification_service),
) -> Response:
    """Mark every notification of the signed in user as read.

    @param session: session of the token sent in the Authorization header.
    @type session: AuthenticatedSession
    @param service: notification service of the request.
    @type service: NotificationService
    @return: empty 204 response.
    @rtype: Response
    @raise UnauthorizedException: if the token is missing or not valid (401).
    """
    service.mark_all_read(session.user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
