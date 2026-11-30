"""Database engine, session factory and declarative base for SQLAlchemy models."""

from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


class Base(DeclarativeBase):
    """Base class inherited by every SQLAlchemy model."""


def get_db() -> Generator[Session, None, None]:
    """Open a database session per request and close it when the request ends.

    Used as a FastAPI dependency with Depends(get_db).

    @return: generator that yields a SQLAlchemy session.
    @rtype: Generator[Session, None, None]
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
