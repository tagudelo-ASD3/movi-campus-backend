"""Tests for the standard error body returned by the exception handlers."""

from fastapi import APIRouter
from fastapi.testclient import TestClient

from app.exceptions import ConflictException
from app.main import create_app


def test_app_exception_uses_standard_error_body():
    """Check that an AppException is returned with its status and the standard error body."""
    app = create_app()
    router = APIRouter()

    @router.get("/boom")
    def boom():
        """Raise a ConflictException to exercise the handler.

        @raise ConflictException: always.
        """
        raise ConflictException("El correo ya está registrado")

    app.include_router(router)
    response = TestClient(app).get("/boom")

    assert response.status_code == 409
    assert response.json() == {
        "error": {"code": "conflict", "message": "El correo ya está registrado", "details": None}
    }
