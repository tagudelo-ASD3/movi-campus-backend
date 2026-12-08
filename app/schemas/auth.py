"""Authentication schemas: login request and session response."""

from pydantic import BaseModel, field_validator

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


class LoginResponse(BaseModel):
    """Session returned after a successful login.

    @ivar access_token: signed JWT that the frontend sends in the Authorization header.
    @ivar token_type: always "bearer".
    @ivar expires_in: seconds until the token expires.
    @ivar user: public data of the user.
    """

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse
