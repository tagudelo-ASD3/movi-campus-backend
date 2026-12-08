"""User schemas: request bodies for the registration and the profile, and public user data."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator

from app.core.constants import (
    MAX_EMAIL_LENGTH,
    MAX_NAME_LENGTH,
    MAX_PASSWORD_BYTES,
    MIN_PASSWORD_LENGTH,
)
from app.core.messages import ValidationMessage
from app.core.patterns import EMAIL_PATTERN, WHITESPACE_PATTERN


class UserProfileFields(BaseModel):
    """Name and email of an account, with the rules shared by the registration and the profile.

    @ivar name: full name of the user.
    @ivar email: email of the user; it is stored in lowercase and without spaces.
    """

    name: str
    email: str

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        """Remove extra spaces from the name and reject an empty or too long one.

        @param value: name sent by the user.
        @type value: str
        @return: the name without spaces at the start and the end.
        @rtype: str
        @raise PydanticCustomError: NAME_REQUIRED if the name is empty, or
            NAME_TOO_LONG if it is longer than MAX_NAME_LENGTH.
        """
        name = value.strip()
        if not name:
            raise ValidationMessage.NAME_REQUIRED.error()
        if len(name) > MAX_NAME_LENGTH:
            raise ValidationMessage.NAME_TOO_LONG.error(max_length=MAX_NAME_LENGTH)
        return name

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        """Normalize the email to lowercase without spaces and check its format.

        @param value: email sent by the user.
        @type value: str
        @return: the normalized email.
        @rtype: str
        @raise PydanticCustomError: EMAIL_INVALID if the email does not have a valid format,
            or EMAIL_TOO_LONG if it is longer than MAX_EMAIL_LENGTH.
        """
        email = value.strip().lower()
        if len(email) > MAX_EMAIL_LENGTH:
            raise ValidationMessage.EMAIL_TOO_LONG.error(max_length=MAX_EMAIL_LENGTH)
        if not EMAIL_PATTERN.match(email):
            raise ValidationMessage.EMAIL_INVALID.error()
        return email



class UserCreate(UserProfileFields):
    """Data sent to create an account.

    @ivar password: plain password; it is hashed before it is stored.
    """

    password: str

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        """Check that the password has no spaces, is not too short and fits in the bcrypt limit.

        @param value: password sent by the user.
        @type value: str
        @return: the same password, unchanged.
        @rtype: str
        @raise PydanticCustomError: PASSWORD_HAS_SPACES if the password has any space,
            tab or line break, PASSWORD_TOO_SHORT if it is shorter than MIN_PASSWORD_LENGTH,
            or PASSWORD_TOO_LONG if it has more than MAX_PASSWORD_BYTES bytes in UTF-8.
        """
        if WHITESPACE_PATTERN.search(value):
            raise ValidationMessage.PASSWORD_HAS_SPACES.error()
        if len(value) < MIN_PASSWORD_LENGTH:
            raise ValidationMessage.PASSWORD_TOO_SHORT.error(min_length=MIN_PASSWORD_LENGTH)
        if len(value.encode("utf-8")) > MAX_PASSWORD_BYTES:
            raise ValidationMessage.PASSWORD_TOO_LONG.error()
        return value


class UserUpdate(UserProfileFields):
    """Data sent to edit the profile; both fields are required and follow the registration rules."""


class UserResponse(BaseModel):
    """Public data of a user; it never includes the password.

    @ivar id: user identifier.
    @ivar name: full name of the user.
    @ivar email: normalized email of the user.
    @ivar photo_url: public URL path of the profile photo, or None when there is no photo.
    @ivar created_at: date and time when the account was created.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    photo_url: Optional[str] = None
    created_at: datetime
