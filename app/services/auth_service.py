"""Authentication service: business rules for creating accounts, signing in and out."""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

import jwt
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants import MAX_NAME_LENGTH
from app.core.identity_providers import IdentityProvider, ProviderAccount
from app.core.security import PasswordHasher, TokenManager
from app.exceptions import ConflictException, UnauthorizedException
from app.models.user import User
from app.repositories.revoked_token_repository import RevokedTokenRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, LoginResponse, SocialLoginRequest
from app.schemas.user import UserCreate, UserResponse


@dataclass(frozen=True)
class AuthenticatedSession:
    """Session of the user that sent a valid access token.

    @ivar user: signed in user.
    @ivar token_id: value of the "jti" claim of the token.
    @ivar expires_at: expiration of the token in UTC, without time zone.
    """

    user: User
    token_id: str
    expires_at: datetime


class AuthService:
    """Business rules for the user accounts.

    EMAIL_TAKEN_MESSAGE is the message returned when the email already exists.
    INVALID_CREDENTIALS_MESSAGE is the generic login error: it does not say
    whether the email or the password was wrong. DUMMY_PASSWORD_HASH is checked
    when the email does not exist or the account has no password, so every
    failure takes the same time. LOGIN_REQUIRED_MESSAGE is returned when the
    request has no token and INVALID_SESSION_MESSAGE when the token is not valid,
    expired, was closed or its user no longer exists.

    @ivar db: database session of the request.
    @ivar users: repository used to read and save users.
    @ivar revoked_tokens: repository of the tokens closed with the logout.
    """

    EMAIL_TAKEN_MESSAGE = "El correo ya está registrado"
    INVALID_CREDENTIALS_MESSAGE = "Correo o contraseña incorrectos"
    LOGIN_REQUIRED_MESSAGE = "Debes iniciar sesión"
    INVALID_SESSION_MESSAGE = "La sesión no es válida o ya expiró"
    DUMMY_PASSWORD_HASH = PasswordHasher.hash("movicampus-dummy-password")

    def __init__(self, db: Session) -> None:
        """Create the service over a database session.

        @param db: open database session.
        @type db: Session
        """
        self.db = db
        self.users = UserRepository(db)
        self.revoked_tokens = RevokedTokenRepository(db)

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
            exist, the account has no password or the password is wrong.
        """
        user = self.users.get_by_email(data.email)
        has_password = user is not None and user.password_hash is not None
        password_hash = user.password_hash if has_password else self.DUMMY_PASSWORD_HASH
        password_ok = PasswordHasher.verify(data.password, password_hash)
        if not has_password or not password_ok:
            raise UnauthorizedException(self.INVALID_CREDENTIALS_MESSAGE)

        return self._open_session(user)

    def login_with_provider(self, provider: IdentityProvider, data: SocialLoginRequest) -> LoginResponse:
        """Sign in with a Google or Apple ID token, creating the account the first time.

        The provider confirms that the email is verified, so the account with that
        email is used if it already exists.

        @param provider: provider that issued the token.
        @type provider: IdentityProvider
        @param data: ID token and optional name sent by the frontend.
        @type data: SocialLoginRequest
        @return: access token, its lifetime in seconds and the public user data.
        @rtype: LoginResponse
        @raise UnauthorizedException: if the provider does not accept the token.
        """
        account = provider.verify(data.id_token)
        user = self.users.get_by_email(account.email)
        if user is None:
            user = self._create_provider_user(account, data.name)
        return self._open_session(user)

    def authenticate(self, token: str) -> AuthenticatedSession:
        """Check an access token and find its user.

        @param token: access token sent in the Authorization header.
        @type token: str
        @return: the user of the token and the data needed to close the session.
        @rtype: AuthenticatedSession
        @raise UnauthorizedException: with INVALID_SESSION_MESSAGE if the token is not
            valid, expired, was closed with the logout or its user no longer exists.
        """
        try:
            claims = TokenManager.decode_access_token(token)
            user_id = int(claims["sub"])
        except (jwt.PyJWTError, ValueError) as exc:
            raise UnauthorizedException(self.INVALID_SESSION_MESSAGE) from exc

        token_id = str(claims["jti"])
        if self.revoked_tokens.is_revoked(token_id):
            raise UnauthorizedException(self.INVALID_SESSION_MESSAGE)
        user = self.users.get_by_id(user_id)
        if user is None:
            raise UnauthorizedException(self.INVALID_SESSION_MESSAGE)

        expires_at = datetime.fromtimestamp(claims["exp"], timezone.utc).replace(tzinfo=None)
        return AuthenticatedSession(user=user, token_id=token_id, expires_at=expires_at)

    def logout(self, session: AuthenticatedSession) -> None:
        """Close a session so its token is no longer accepted.

        @param session: session of the token sent in the request.
        @type session: AuthenticatedSession
        """
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        self.revoked_tokens.revoke(session.token_id, session.expires_at, now)

    def _create_provider_user(self, account: ProviderAccount, name: Optional[str]) -> User:
        """Create an account without password for a Google or Apple user.

        The name is taken from the token, then from the request and at last from
        the part of the email before the @.

        @param account: email and name read from the token.
        @type account: ProviderAccount
        @param name: name sent by the frontend.
        @type name: Optional[str]
        @return: the created user, or the one that another request created at the same time.
        @rtype: User
        @raise IntegrityError: if the database rejects the user and no user has the email.
        """
        full_name = (account.name or name or account.email.split("@")[0])[:MAX_NAME_LENGTH]
        user = User(name=full_name, email=account.email, password_hash=None)
        try:
            return self.users.create(user)
        except IntegrityError:
            self.db.rollback()
            existing = self.users.get_by_email(account.email)
            if existing is None:
                raise
            return existing

    def _open_session(self, user: User) -> LoginResponse:
        """Create the access token of a user that already proved who they are.

        @param user: user that signs in.
        @type user: User
        @return: access token, its lifetime in seconds and the public user data.
        @rtype: LoginResponse
        """
        return LoginResponse(
            access_token=TokenManager.create_access_token(user.id),
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=UserResponse.model_validate(user),
        )
