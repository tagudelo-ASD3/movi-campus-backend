"""SQLAlchemy models; every model must be imported here so Alembic can detect it."""

from app.core.database import Base
from app.models.user import User

__all__ = ["Base", "User"]
