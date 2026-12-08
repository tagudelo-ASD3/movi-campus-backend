"""Authentication schemas: login requests and session response."""

from typing import Optional

from pydantic import BaseModel, field_validator

from app.core.constants import MAX_NAME_LENGTH
from app.core.messages import ValidationMessage
from app.schemas.user import UserResponse


class LoginRequest(BaseModel):
    """Credentials sent to sign in.

    The password has no format rules here: a wrong password must get the
    generic 401 answer, not a hint about the rules.

    @ivar email: email of the account; it is compared in lowercase and without spaces.
    @ivar password: plain password of the account.
    """

    email: str
    password: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        """Normalize the email the same way it is saved in the registration.

        @param value: email sent by the user.
        @type value: str
        @return: the email in lowercase and without spaces at the start and the end.
        @rtype: str
        @raise PydanticCustomError: EMAIL_REQUIRED if the email is empty.
        """
        email = value.strip().lower()
        if not email:
            raise ValidationMessage.EMAIL_REQUIRED.error()
        return email

    @field_validator("password")
    @classmethod
    def require_password(cls, value: str) -> str:
        """Reject an empty password.

        @param value: password sent by the user.
        @type value: str
        @return: the same password, unchanged.
        @rtype: str
        @raise PydanticCustomError: PASSWORD_REQUIRED if the password is empty.
        """
        if not value:
            raise ValidationMessage.PASSWORD_REQUIRED.error()
        return value


class SocialLoginRequest(BaseModel):
    """ID token sent to sign in with Google or Apple.

    @ivar id_token: ID token that the provider gave to the frontend.
    @ivar name: optional full name. Apple sends the name to the frontend only the
        first time and never inside the token, so the frontend may send it here.
    """

    id_token: str
    name: Optional[str] = None

    @field_validator("id_token")
    @classmethod
    def require_id_token(cls, value: str) -> str:
        """Remove spaces at the start and the end of the token and reject an empty one.

        @param value: token sent by the frontend.
        @type value: str
        @return: the token without spaces at the start and the end.
        @rtype: str
        @raise PydanticCustomError: ID_TOKEN_REQUIRED if the token is empty.
        """
        token = value.strip()
        if not token:
            raise ValidationMessage.ID_TOKEN_REQUIRED.error()
        return token

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: Optional[str]) -> Optional[str]:
        """Remove extra spaces from the name and reject a too long one.

        @param value: name sent by the frontend.
        @type value: Optional[str]
        @return: the name without spaces at the start and the end, or None if it is empty.
        @rtype: Optional[str]
        @raise PydanticCustomError: NAME_TOO_LONG if it is longer than MAX_NAME_LENGTH.
        """
        name = (value or "").strip()
        if len(name) > MAX_NAME_LENGTH:
            raise ValidationMessage.NAME_TOO_LONG.error(max_length=MAX_NAME_LENGTH)
        return name or None


class LoginResponse(BaseModel):
    """Session returned after a successful login with any method.

    @ivar access_token: signed JWT that the frontend sends in the Authorization header.
    @ivar token_type: always "bearer".
    @ivar expires_in: seconds until the token expires.
    @ivar user: public data of the user.
    """

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse
