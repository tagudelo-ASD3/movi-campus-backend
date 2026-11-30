"""Exception handlers that turn every error into the standard JSON error body."""

import logging
from typing import Any, Optional

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.exceptions.base import AppException

logger = logging.getLogger(__name__)


def _error_body(code: str, message: str, details: Optional[Any] = None) -> dict:
    """Build the standard JSON error body.

    @param code: internal error code, for example not_found.
    @type code: str
    @param message: human readable message for the user.
    @type message: str
    @param details: additional error information.
    @type details: Optional[Any]
    @return: dictionary shaped as {"error": {"code", "message", "details"}}.
    @rtype: dict
    """
    return {"error": {"code": code, "message": message, "details": details}}


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    """Turn an AppException into the standard error response.

    @param request: request that raised the error.
    @type request: Request
    @param exc: exception raised by the application.
    @type exc: AppException
    @return: response with the exception HTTP status.
    @rtype: JSONResponse
    """
    return JSONResponse(status_code=exc.status_code, content=_error_body(exc.code, exc.message, exc.details))


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Turn Pydantic validation errors into the standard error response.

    @param request: request with the invalid data.
    @type request: Request
    @param exc: validation error raised by FastAPI.
    @type exc: RequestValidationError
    @return: 422 response with the invalid fields listed in details.
    @rtype: JSONResponse
    """
    details = [{"field": ".".join(str(p) for p in err["loc"][1:]), "message": err["msg"]} for err in exc.errors()]
    return JSONResponse(status_code=422, content=_error_body("validation_error", "Los datos enviados no son válidos", details))


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Log any unhandled error and return a 500 response without exposing internals.

    @param request: request that raised the error.
    @type request: Request
    @param exc: unhandled exception.
    @type exc: Exception
    @return: 500 response with the generic message.
    @rtype: JSONResponse
    """
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content=_error_body("internal_error", "Ocurrió un error inesperado"))


def register_exception_handlers(app: FastAPI) -> None:
    """Register every exception handler in the application.

    @param app: FastAPI application where the handlers are registered.
    @type app: FastAPI
    """
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
