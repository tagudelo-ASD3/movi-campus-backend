"""Authentication endpoints: account registration and login with email, Google or Apple."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core import identity_providers
from app.core.database import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, LoginResponse, SocialLoginRequest
from app.schemas.user import UserCreate, UserResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Autenticación"])


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    """Build the authentication service for the current request.

    @param db: database session of the request.
    @type db: Session
    @return: service bound to the request session.
    @rtype: AuthService
    """
    return AuthService(db)


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, service: AuthService = Depends(get_auth_service)) -> User:
    """Create an account with email and password.

    @param data: name, email and password of the new account.
    @type data: UserCreate
    @param service: authentication service of the request.
    @type service: AuthService
    @return: the created user; response_model UserResponse keeps only its public data.
    @rtype: User
    @raise ConflictException: if the email is already registered (409).
    """
    return service.register_user(data)


@router.post("/login", response_model=LoginResponse)
def login(data: LoginRequest, service: AuthService = Depends(get_auth_service)) -> LoginResponse:
    """Sign in with email and password and receive an access token.

    @param data: email and password of the account.
    @type data: LoginRequest
    @param service: authentication service of the request.
    @type service: AuthService
    @return: access token, its lifetime in seconds and the public user data.
    @rtype: LoginResponse
    @raise UnauthorizedException: if the credentials are wrong (401, generic message).
    """
    return service.login(data)


@router.post("/google", response_model=LoginResponse)
def login_with_google(data: SocialLoginRequest, service: AuthService = Depends(get_auth_service)) -> LoginResponse:
    """Sign in with a Google ID token; the account is created the first time.

    @param data: Google ID token and optional name.
    @type data: SocialLoginRequest
    @param service: authentication service of the request.
    @type service: AuthService
    @return: access token, its lifetime in seconds and the public user data.
    @rtype: LoginResponse
    @raise UnauthorizedException: if Google does not confirm the token (401).
    """
    return service.login_with_provider(identity_providers.google, data)


@router.post("/apple", response_model=LoginResponse)
def login_with_apple(data: SocialLoginRequest, service: AuthService = Depends(get_auth_service)) -> LoginResponse:
    """Sign in with an Apple ID token; the account is created the first time.

    @param data: Apple ID token and the name, which Apple sends only the first time.
    @type data: SocialLoginRequest
    @param service: authentication service of the request.
    @type service: AuthService
    @return: access token, its lifetime in seconds and the public user data.
    @rtype: LoginResponse
    @raise UnauthorizedException: if Apple does not confirm the token (401).
    """
    return service.login_with_provider(identity_providers.apple, data)
