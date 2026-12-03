"""Authentication endpoints: account registration."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.user import UserCreate, UserResponse
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, db: Session = Depends(get_db)) -> UserResponse:
    """Create an account with email and password.

    @param data: name, email and password of the new account.
    @type data: UserCreate
    @param db: database session of the request.
    @type db: Session
    @return: public data of the created user, without the password.
    @rtype: UserResponse
    @raise ConflictException: if the email is already registered (409).
    """
    return auth_service.register_user(db, data)
