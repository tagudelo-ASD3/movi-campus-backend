"""Application entry point: builds the FastAPI app with CORS, error handlers and routers."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.constants import UPLOADS_URL_PATH
from app.exceptions.handlers import register_exception_handlers
from app.routers import api_router


def create_app() -> FastAPI:
    """Create and configure the MoviCampus FastAPI application.

    Registers the CORS middleware, the exception handlers, the main router
    under the prefix defined in API_PREFIX and the UPLOAD_DIR folder, served at
    UPLOADS_URL_PATH so the frontend can show the profile photos.

    @return: FastAPI instance ready to be served by uvicorn.
    @rtype: FastAPI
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

    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    app.mount(UPLOADS_URL_PATH, StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

    return app


app = create_app()
