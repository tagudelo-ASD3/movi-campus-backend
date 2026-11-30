from typing import Any, Optional


class AppException(Exception):
    """Excepción base de la aplicación.

    Cada subclase define su código HTTP, un código interno y un mensaje por
    defecto. Los manejadores la convierten en la respuesta de error estándar.
    """

    status_code: int = 500
    code: str = "internal_error"
    message: str = "Ocurrió un error inesperado"

    def __init__(self, message: Optional[str] = None, details: Optional[Any] = None) -> None:
        """Crea la excepción con un mensaje y detalles opcionales.

        :param message: mensaje para el usuario. Si es ``None`` se usa el mensaje por defecto de la clase.
        :type message: Optional[str]
        :param details: información adicional del error, por ejemplo los campos inválidos.
        :type details: Optional[Any]
        """
        self.message = message or self.message
        self.details = details
        super().__init__(self.message)


class BadRequestException(AppException):
    """La solicitud no cumple una regla de negocio (HTTP 400)."""

    status_code = 400
    code = "bad_request"
    message = "La solicitud no es válida"


class UnauthorizedException(AppException):
    """No hay sesión o el token no es válido (HTTP 401)."""

    status_code = 401
    code = "unauthorized"
    message = "No autorizado"


class ForbiddenException(AppException):
    """El usuario no tiene permiso para la acción (HTTP 403)."""

    status_code = 403
    code = "forbidden"
    message = "No tienes permiso para esta acción"


class NotFoundException(AppException):
    """El recurso solicitado no existe (HTTP 404)."""

    status_code = 404
    code = "not_found"
    message = "El recurso no existe"


class ConflictException(AppException):
    """El recurso ya existe o choca con otro (HTTP 409)."""

    status_code = 409
    code = "conflict"
    message = "El recurso ya existe"
