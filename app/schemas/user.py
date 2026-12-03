"""User schemas: request body for the registration and public user data."""

import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator
from pydantic_core import PydanticCustomError

EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
MIN_PASSWORD_LENGTH = 6


class UserCreate(BaseModel):
    """Data sent to create an account.

    EMAIL_PATTERN is the same email rule used by the frontend, and
    MIN_PASSWORD_LENGTH is the minimum length of the password.

    @ivar name: full name of the user.
    @ivar email: email of the user; it is stored in lowercase and without spaces.
    @ivar password: plain password; it is hashed before it is stored.
    """

    name: str
    email: str
    password: str

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        """Remove extra spaces from the name and reject an empty one.

        @param value: name sent by the user.
        @type value: str
        @return: the name without spaces at the start and the end.
        @rtype: str
        @raise PydanticCustomError: if the name is empty.
        """
        name = value.strip()
        if not name:
            raise PydanticCustomError("name_required", "El nombre es obligatorio")
        return name

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        """Normalize the email to lowercase without spaces and check its format.

        @param value: email sent by the user.
        @type value: str
        @return: the normalized email.
        @rtype: str
        @raise PydanticCustomError: if the email does not have a valid format.
        """
        email = value.strip().lower()
        if not EMAIL_PATTERN.match(email):
            raise PydanticCustomError("email_invalid", "El correo no es válido")
        return email

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        """Check that the password has the minimum length.

        @param value: password sent by the user.
        @type value: str
        @return: the same password, unchanged.
        @rtype: str
        @raise PydanticCustomError: if the password is shorter than MIN_PASSWORD_LENGTH.
        """
        if len(value) < MIN_PASSWORD_LENGTH:
            raise PydanticCustomError(
                "password_too_short", "La contraseña debe tener al menos 6 caracteres"
            )
        return value


class UserResponse(BaseModel):
    """Public data of a user; it never includes the password.

    @ivar id: user identifier.
    @ivar name: full name of the user.
    @ivar email: normalized email of the user.
    @ivar created_at: date and time when the account was created.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    created_at: datetime
