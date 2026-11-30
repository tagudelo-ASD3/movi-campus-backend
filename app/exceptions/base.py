"""Base application exception and its subclasses mapped to HTTP status codes."""

from typing import Any, Optional


class AppException(Exception):
    """Base application exception.

    Each subclass defines its HTTP status, an internal code and a default
    message. The handlers turn it into the standard error response.
    """

    status_code: int = 500
    code: str = "internal_error"
    message: str = "Ocurrió un error inesperado"

    def __init__(self, message: Optional[str] = None, details: Optional[Any] = None) -> None:
        """Create the exception with an optional message and details.

        @param message: message shown to the user. If None, the class default message is used.
        @type message: Optional[str]
        @param details: additional error information, for example the invalid fields.
        @type details: Optional[Any]
        """
        self.message = message or self.message
        self.details = details
        super().__init__(self.message)


class BadRequestException(AppException):
    """The request breaks a business rule (HTTP 400)."""

    status_code = 400
    code = "bad_request"
    message = "La solicitud no es válida"


class UnauthorizedException(AppException):
    """There is no session or the token is invalid (HTTP 401)."""

    status_code = 401
    code = "unauthorized"
    message = "No autorizado"


class ForbiddenException(AppException):
    """The user is not allowed to perform the action (HTTP 403)."""

    status_code = 403
    code = "forbidden"
    message = "No tienes permiso para esta acción"


class NotFoundException(AppException):
    """The requested resource does not exist (HTTP 404)."""

    status_code = 404
    code = "not_found"
    message = "El recurso no existe"


class ConflictException(AppException):
    """The resource already exists or conflicts with another one (HTTP 409)."""

    status_code = 409
    code = "conflict"
    message = "El recurso ya existe"
