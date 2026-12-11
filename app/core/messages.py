"""Validation messages in Spanish, each one with a numeric code."""

from enum import Enum
from typing import Any, Optional

from pydantic_core import PydanticCustomError


class ValidationMessage(Enum):
    """Catalog of the validation messages returned in the 422 responses.

    Each member has a numeric code, the Pydantic error type it translates and
    the text in Spanish, which may have placeholders like {min_length}.
    The codes are grouped by kind of error:

    - 1000 to 1099: general errors of the request body.
    - 1100 to 1199: wrong data type.
    - 1200 to 1299: dates.
    - 1300 to 1399: length and numeric limits.
    - 1400 to 1499: allowed values.
    - 2000 to 2099: rules of the user account.
    - 3000 to 3099: rules of the trips.

    @ivar code: numeric code sent to the frontend.
    @ivar error_type: Pydantic error type that the message translates.
    @ivar text: message in Spanish.
    """

    INVALID_VALUE = (1000, "invalid_value", "El valor no es válido")
    REQUIRED = (1001, "missing", "Este campo es obligatorio")
    INVALID_JSON = (1002, "json_invalid", "El cuerpo de la petición no es un JSON válido")
    BODY_NOT_OBJECT = (1003, "model_attributes_type", "El cuerpo de la petición debe ser un objeto JSON")
    CUSTOM_VALUE_ERROR = (1004, "value_error", "{error}")

    NOT_OBJECT = (1101, "dict_type", "Debe ser un objeto")
    NOT_LIST = (1102, "list_type", "Debe ser una lista")
    NOT_TEXT = (1103, "string_type", "Debe ser un texto")
    NOT_INTEGER = (1104, "int_type", "Debe ser un número entero")
    INTEGER_PARSING = (1105, "int_parsing", "Debe ser un número entero")
    INTEGER_FROM_FLOAT = (1106, "int_from_float", "Debe ser un número entero")
    NOT_NUMBER = (1107, "float_type", "Debe ser un número")
    NUMBER_PARSING = (1108, "float_parsing", "Debe ser un número")
    NOT_BOOLEAN = (1109, "bool_type", "Debe ser verdadero o falso")
    BOOLEAN_PARSING = (1110, "bool_parsing", "Debe ser verdadero o falso")

    NOT_DATE = (1201, "date_type", "Debe ser una fecha válida")
    DATE_PARSING = (1202, "date_parsing", "Debe ser una fecha válida")
    DATE_FROM_DATETIME = (1203, "date_from_datetime_parsing", "Debe ser una fecha válida")
    NOT_DATETIME = (1204, "datetime_type", "Debe ser una fecha y hora válidas")
    DATETIME_PARSING = (1205, "datetime_parsing", "Debe ser una fecha y hora válidas")
    DATETIME_FROM_DATE = (1206, "datetime_from_date_parsing", "Debe ser una fecha y hora válidas")

    TEXT_TOO_SHORT = (1301, "string_too_short", "Debe tener al menos {min_length} caracteres")
    TEXT_TOO_LONG = (1302, "string_too_long", "Debe tener máximo {max_length} caracteres")
    LIST_TOO_SHORT = (1303, "too_short", "Debe tener al menos {min_length} elementos")
    LIST_TOO_LONG = (1304, "too_long", "Debe tener máximo {max_length} elementos")
    GREATER_THAN = (1305, "greater_than", "Debe ser mayor que {gt}")
    GREATER_THAN_EQUAL = (1306, "greater_than_equal", "Debe ser mayor o igual que {ge}")
    LESS_THAN = (1307, "less_than", "Debe ser menor que {lt}")
    LESS_THAN_EQUAL = (1308, "less_than_equal", "Debe ser menor o igual que {le}")

    NOT_ALLOWED_VALUE = (1401, "literal_error", "Debe ser uno de estos valores: {expected}")
    NOT_ALLOWED_OPTION = (1402, "enum", "Debe ser uno de estos valores: {expected}")

    NAME_REQUIRED = (2001, "name_required", "El nombre es obligatorio")
    EMAIL_INVALID = (2002, "email_invalid", "El correo no es válido")
    PASSWORD_TOO_SHORT = (2003, "password_too_short", "La contraseña debe tener al menos {min_length} caracteres")
    NAME_TOO_LONG = (2004, "name_too_long", "El nombre debe tener máximo {max_length} caracteres")
    EMAIL_TOO_LONG = (2005, "email_too_long", "El correo debe tener máximo {max_length} caracteres")
    PASSWORD_TOO_LONG = (2006, "password_too_long", "La contraseña es demasiado larga")
    PASSWORD_HAS_SPACES = (2007, "password_has_spaces", "La contraseña no puede tener espacios")
    EMAIL_REQUIRED = (2008, "email_required", "El correo es obligatorio")
    PASSWORD_REQUIRED = (2009, "password_required", "La contraseña es obligatoria")
    ID_TOKEN_REQUIRED = (2010, "id_token_required", "El token del proveedor es obligatorio")

    SAME_STOP = (3001, "same_stop", "El origen y el destino deben ser paradas distintas")

    def __init__(self, code: int, error_type: str, text: str) -> None:
        """Store the parts of the member value.

        @param code: numeric code sent to the frontend.
        @type code: int
        @param error_type: Pydantic error type that the message translates.
        @type error_type: str
        @param text: message in Spanish, with optional placeholders.
        @type text: str
        """
        self.code = code
        self.error_type = error_type
        self.text = text

    @classmethod
    def from_error_type(cls, error_type: str) -> Optional["ValidationMessage"]:
        """Find the message that translates a Pydantic error type.

        @param error_type: type of the Pydantic error, for example missing.
        @type error_type: str
        @return: the matching message, or None if the type is not in the catalog.
        @rtype: Optional[ValidationMessage]
        """
        return next((member for member in cls if member.error_type == error_type), None)

    def format(self, context: Optional[dict] = None) -> str:
        """Fill the placeholders of the text with the values of the error context.

        @param context: values of the Pydantic error, for example {"min_length": 6}.
        @type context: Optional[dict]
        @return: the final message, or the INVALID_VALUE text if a placeholder has no value.
        @rtype: str
        """
        values = dict(context or {})
        if "expected" in values:
            values["expected"] = str(values["expected"]).replace(" or ", " o ")
        try:
            return self.text.format(**values)
        except (KeyError, IndexError):
            return ValidationMessage.INVALID_VALUE.text

    def error(self, **context: Any) -> PydanticCustomError:
        """Build the Pydantic error that a custom validator raises.

        @param context: values for the placeholders of the text.
        @type context: Any
        @return: error with this member type and text.
        @rtype: PydanticCustomError
        """
        return PydanticCustomError(self.error_type, self.text, context or None)
