from typing import Any, Optional


class AppException(Exception):
    status_code: int = 500
    code: str = "internal_error"
    message: str = "Ocurrió un error inesperado"

    def __init__(self, message: Optional[str] = None, details: Optional[Any] = None) -> None:
        self.message = message or self.message
        self.details = details
        super().__init__(self.message)


class BadRequestException(AppException):
    status_code = 400
    code = "bad_request"
    message = "La solicitud no es válida"


class UnauthorizedException(AppException):
    status_code = 401
    code = "unauthorized"
    message = "No autorizado"


class ForbiddenException(AppException):
    status_code = 403
    code = "forbidden"
    message = "No tienes permiso para esta acción"


class NotFoundException(AppException):
    status_code = 404
    code = "not_found"
    message = "El recurso no existe"


class ConflictException(AppException):
    status_code = 409
    code = "conflict"
    message = "El recurso ya existe"
