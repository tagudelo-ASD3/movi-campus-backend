import logging
from typing import Any, Optional

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.exceptions.base import AppException

logger = logging.getLogger(__name__)


def _error_body(code: str, message: str, details: Optional[Any] = None) -> dict:
    """Arma el cuerpo JSON estándar de los errores.

    :param code: código interno del error, por ejemplo ``not_found``.
    :type code: str
    :param message: mensaje legible para el usuario.
    :type message: str
    :param details: información adicional del error.
    :type details: Optional[Any]
    :return: diccionario con la forma ``{"error": {"code", "message", "details"}}``.
    :rtype: dict
    """
    return {"error": {"code": code, "message": message, "details": details}}


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    """Convierte una ``AppException`` en la respuesta de error estándar.

    :param request: petición que originó el error.
    :type request: Request
    :param exc: excepción lanzada por la aplicación.
    :type exc: AppException
    :return: respuesta con el código HTTP de la excepción.
    :rtype: JSONResponse
    """
    return JSONResponse(status_code=exc.status_code, content=_error_body(exc.code, exc.message, exc.details))


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Convierte los errores de validación de Pydantic en la respuesta estándar.

    :param request: petición con los datos inválidos.
    :type request: Request
    :param exc: error de validación generado por FastAPI.
    :type exc: RequestValidationError
    :return: respuesta 422 con la lista de campos inválidos en ``details``.
    :rtype: JSONResponse
    """
    details = [{"field": ".".join(str(p) for p in err["loc"][1:]), "message": err["msg"]} for err in exc.errors()]
    return JSONResponse(status_code=422, content=_error_body("validation_error", "Los datos enviados no son válidos", details))


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Registra en el log cualquier error no controlado y responde 500 sin exponer detalles.

    :param request: petición que originó el error.
    :type request: Request
    :param exc: excepción no controlada.
    :type exc: Exception
    :return: respuesta 500 con el mensaje genérico.
    :rtype: JSONResponse
    """
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content=_error_body("internal_error", "Ocurrió un error inesperado"))


def register_exception_handlers(app: FastAPI) -> None:
    """Registra en la aplicación todos los manejadores de excepciones.

    :param app: aplicación FastAPI donde se registran los manejadores.
    :type app: FastAPI
    """
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
