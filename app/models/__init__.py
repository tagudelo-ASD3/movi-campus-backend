"""SQLAlchemy models; every model must be imported here so Alembic can detect it."""

from app.core.database import Base

__all__ = ["Base"]
