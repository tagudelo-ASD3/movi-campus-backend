"""Shared pytest fixtures and test environment variables."""

import os
import tempfile

os.environ.update(
    {
        "DB_HOST": "localhost",
        "DB_USER": "test",
        "DB_PASSWORD": "test",
        "DB_NAME": "movicampus_test",
        "CORS_ORIGINS": '["http://localhost:5173"]',
        "JWT_SECRET_KEY": "test-secret-key-only-for-pytest-0123456789",
        "GOOGLE_CLIENT_ID": "test-google-client-id.apps.googleusercontent.com",
        "APPLE_CLIENT_ID": "co.edu.movicampus.test",
        "UPLOAD_DIR": tempfile.mkdtemp(prefix="movicampus-uploads-"),
    }
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture
def client() -> TestClient:
    """Provide an HTTP test client for the application.

    @return: test client bound to the FastAPI app.
    @rtype: TestClient
    """
    return TestClient(app)


@pytest.fixture
def session():
    """Empty in-memory SQLite database with every table created and foreign keys enforced.

    @return: open database session.
    @rtype: Session
    """
    from sqlalchemy import create_engine, event
    from sqlalchemy.orm import Session

    from app import models  # noqa: F401  (registers every table in Base.metadata)
    from app.core.database import Base

    engine = create_engine("sqlite://")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        """Turn on foreign keys, which SQLite ignores by default, as MySQL enforces them.

        @param dbapi_connection: raw SQLite connection that was just opened.
        @type dbapi_connection: sqlite3.Connection
        @param connection_record: pool record of the connection (not used).
        @type connection_record: object
        """
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    with Session(engine) as db_session:
        yield db_session
    Base.metadata.drop_all(engine)
