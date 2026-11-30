"""Application entry point: builds the FastAPI app with CORS, error handlers and routers."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.exceptions.handlers import register_exception_handlers
from app.routers import api_router


def create_app() -> FastAPI:
    """Create and configure the MoviCampus FastAPI application.

    Registers the CORS middleware, the exception handlers and the main router
    under the prefix defined in API_PREFIX.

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

    return app


app = create_app()
