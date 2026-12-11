"""SQLAlchemy models; every model must be imported here so Alembic can detect it."""

from app.core.database import Base
from app.models.bus import Bus
from app.models.favorite import Favorite
from app.models.notification import Notification
from app.models.notification_preference import NotificationPreference
from app.models.recent import Recent
from app.models.revoked_token import RevokedToken
from app.models.route import Route
from app.models.route_stop import RouteStop
from app.models.stop import Stop
from app.models.user import User

__all__ = [
    "Base",
    "Bus",
    "Favorite",
    "Notification",
    "NotificationPreference",
    "Recent",
    "RevokedToken",
    "Route",
    "RouteStop",
    "Stop",
    "User",
]
