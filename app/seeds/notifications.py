"""Notification seed: sends the sample notifications of the frontend to one user."""

import sys
from typing import List

from sqlalchemy.orm import Session

from app.models.notification import Notification, NotificationType
from app.repositories.user_repository import UserRepository
from app.services.notification_service import NotificationService

SAMPLES = [
    (NotificationType.SERVICE, "Cambio de servicio", "La Ruta Campus Norte presenta un desvío temporal por mantenimiento."),
    (NotificationType.FAVORITE, "Ruta favorita", "Tu ruta favorita tiene un bus disponible."),
    (NotificationType.STOP, "Parada cercana", "Estás cerca de Parada Cafetería. Tu parada de bajada es la siguiente."),
    (NotificationType.OPERATIONAL, "Aviso operativo", "Reporte de incidencia en Parada Laboratorios. Se recomienda usar ruta alterna."),
]


def seed_notifications(session: Session, email: str) -> List[Notification]:
    """Send the sample notifications to a user through NotificationService.notify.

    The kinds that the user turned off are skipped, the same as a real notification.

    @param session: open database session.
    @type session: Session
    @param email: email of the user, as it was registered.
    @type email: str
    @return: the notifications that were created.
    @rtype: List[Notification]
    @raise ValueError: if there is no user with that email.
    """
    user = UserRepository(session).get_by_email(email.strip().lower())
    if user is None:
        raise ValueError(f"There is no user with the email '{email}'")
    service = NotificationService(session)
    created = (service.notify(user.id, kind, title, message) for kind, title, message in SAMPLES)
    return [notification for notification in created if notification is not None]


def main() -> None:
    """Read the email from the command line and send it the sample notifications.

    Usage: python -m app.seeds.notifications <email>
    """
    from app.core.database import SessionLocal

    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -m app.seeds.notifications <email>")
    with SessionLocal() as session:
        created = seed_notifications(session, sys.argv[1])
    print(f"{len(created)} notifications created")


if __name__ == "__main__":
    main()
