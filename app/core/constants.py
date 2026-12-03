"""Application constants shared by the different layers."""

MIN_PASSWORD_LENGTH = 6

DEFAULT_VALIDATION_MESSAGE = "El valor no es válido"

VALIDATION_MESSAGES = {
    "missing": "Este campo es obligatorio",
    "json_invalid": "El cuerpo de la petición no es un JSON válido",
    "model_attributes_type": "El cuerpo de la petición debe ser un objeto JSON",
    "dict_type": "Debe ser un objeto",
    "list_type": "Debe ser una lista",
    "string_type": "Debe ser un texto",
    "int_type": "Debe ser un número entero",
    "int_parsing": "Debe ser un número entero",
    "int_from_float": "Debe ser un número entero",
    "float_type": "Debe ser un número",
    "float_parsing": "Debe ser un número",
    "bool_type": "Debe ser verdadero o falso",
    "bool_parsing": "Debe ser verdadero o falso",
    "date_type": "Debe ser una fecha válida",
    "date_parsing": "Debe ser una fecha válida",
    "date_from_datetime_parsing": "Debe ser una fecha válida",
    "datetime_type": "Debe ser una fecha y hora válidas",
    "datetime_parsing": "Debe ser una fecha y hora válidas",
    "datetime_from_date_parsing": "Debe ser una fecha y hora válidas",
    "string_too_short": "Debe tener al menos {min_length} caracteres",
    "string_too_long": "Debe tener máximo {max_length} caracteres",
    "too_short": "Debe tener al menos {min_length} elementos",
    "too_long": "Debe tener máximo {max_length} elementos",
    "greater_than": "Debe ser mayor que {gt}",
    "greater_than_equal": "Debe ser mayor o igual que {ge}",
    "less_than": "Debe ser menor que {lt}",
    "less_than_equal": "Debe ser menor o igual que {le}",
    "literal_error": "Debe ser uno de estos valores: {expected}",
    "enum": "Debe ser uno de estos valores: {expected}",
}
