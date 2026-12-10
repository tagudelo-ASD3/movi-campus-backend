"""Authentication endpoints: account registration, login with email, Google or Apple, and logout."""

from fastapi import APIRouter, Depends, Response, status

from app.core import identity_providers
from app.models.user import User
from app.routers.dependencies import get_auth_service, get_current_session
from app.schemas.auth import LoginRequest, LoginResponse, SocialLoginRequest
from app.schemas.user import UserCreate, UserResponse
from app.services.auth_service import AuthenticatedSession, AuthService

router = APIRouter(prefix="/auth", tags=["Autenticación"])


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


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    session: AuthenticatedSession = Depends(get_current_session),
    service: AuthService = Depends(get_auth_service),
) -> Response:
    """Close the session of the token sent in the Authorization header.

    @param session: session of the token; the dependency rejects a missing or invalid token.
    @type session: AuthenticatedSession
    @param service: authentication service of the request.
    @type service: AuthService
    @return: empty 204 response.
    @rtype: Response
    @raise UnauthorizedException: if the token is missing, not valid or already closed (401).
    """
    service.logout(session)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
