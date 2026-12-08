"""Shared pytest fixtures and test environment variables."""

import os

os.environ.update(
    {
        "DB_HOST": "localhost",
        "DB_USER": "test",
        "DB_PASSWORD": "test",
        "DB_NAME": "movicampus_test",
        "CORS_ORIGINS": '["http://localhost:5173"]',
        "JWT_SECRET_KEY": "test-secret-key-only-for-pytest-0123456789",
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
