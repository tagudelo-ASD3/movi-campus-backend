"""Authentication endpoints: account registration."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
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
