"""Authentication service: business rules for creating accounts and signing in."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import PasswordHasher, TokenManager
from app.exceptions import ConflictException, UnauthorizedException
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, LoginResponse
from app.schemas.user import UserCreate, UserResponse


class AuthService:
    """Business rules for the user accounts.

    EMAIL_TAKEN_MESSAGE is the message returned when the email already exists.
    INVALID_CREDENTIALS_MESSAGE is the generic login error: it does not say
    whether the email or the password was wrong. DUMMY_PASSWORD_HASH is checked
    when the email does not exist, so both failures take the same time.

    @ivar db: database session of the request.
    @ivar users: repository used to read and save users.
    """

    EMAIL_TAKEN_MESSAGE = "El correo ya está registrado"
    INVALID_CREDENTIALS_MESSAGE = "Correo o contraseña incorrectos"
    DUMMY_PASSWORD_HASH = PasswordHasher.hash("movicampus-dummy-password")

    def __init__(self, db: Session) -> None:
        """Create the service over a database session.

        @param db: open database session.
        @type db: Session
        """
        self.db = db
        self.users = UserRepository(db)

    def register_user(self, data: UserCreate) -> User:
        """Create an account with a hashed password.

        @param data: validated registration data with the email already normalized.
        @type data: UserCreate
        @return: the created user.
        @rtype: User
        @raise ConflictException: if another account already uses the email.
        """
        if self.users.get_by_email(data.email) is not None:
            raise ConflictException(self.EMAIL_TAKEN_MESSAGE)

        user = User(
            name=data.name, email=data.email, password_hash=PasswordHasher.hash(data.password)
        )
        try:
            return self.users.create(user)
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictException(self.EMAIL_TAKEN_MESSAGE) from exc

    def login(self, data: LoginRequest) -> LoginResponse:
        """Check the credentials and open a session with a new access token.

        @param data: email, already normalized, and password of the account.
        @type data: LoginRequest
        @return: access token, its lifetime in seconds and the public user data.
        @rtype: LoginResponse
        @raise UnauthorizedException: with a generic message if the email does not
            exist or the password is wrong.
        """
        user = self.users.get_by_email(data.email)
        password_hash = user.password_hash if user is not None else self.DUMMY_PASSWORD_HASH
        password_ok = PasswordHasher.verify(data.password, password_hash)
        if user is None or not password_ok:
            raise UnauthorizedException(self.INVALID_CREDENTIALS_MESSAGE)

        return LoginResponse(
            access_token=TokenManager.create_access_token(user.id),
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=UserResponse.model_validate(user),
        )
