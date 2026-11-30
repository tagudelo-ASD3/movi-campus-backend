from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.exceptions.handlers import register_exception_handlers
from app.routers import api_router


def create_app() -> FastAPI:
    """Crea y configura la aplicación FastAPI de MoviCampus.

    Registra el middleware de CORS, los manejadores de excepciones y el
    router principal bajo el prefijo definido en ``API_PREFIX``.

    :return: instancia de FastAPI lista para ejecutarse con uvicorn.
    :rtype: FastAPI
    """
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        docs_url="/docs",
        redoc_url=None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.API_PREFIX)

    return app


app = create_app()
