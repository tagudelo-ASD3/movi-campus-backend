"""Health check endpoint used to verify that the API is running."""

from fastapi import APIRouter

from app.core.config import settings

router = APIRouter(tags=["Salud"])


@router.get("/health")
def health_check() -> dict:
    """Report that the API is online.

    @return: status, name and version of the application.
    @rtype: dict
    """
    return {"status": "ok", "app": settings.APP_NAME, "version": settings.APP_VERSION}
