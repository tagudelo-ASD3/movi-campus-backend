from fastapi import APIRouter

from app.core.config import settings

router = APIRouter(tags=["Salud"])


@router.get("/health")
def health_check() -> dict:
    """Indica que la API está en línea.

    :return: estado, nombre y versión de la aplicación.
    :rtype: dict
    """
    return {"status": "ok", "app": settings.APP_NAME, "version": settings.APP_VERSION}
