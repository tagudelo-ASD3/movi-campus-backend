"""Authentication service: business rules for creating accounts."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.exceptions import ConflictException
from app.models.user import User
from app.repositories import user_repository
from app.schemas.user import UserCreate

EMAIL_TAKEN_MESSAGE = "El correo ya está registrado"


def register_user(db: Session, data: UserCreate) -> User:
    """Create an account with a hashed password.

    EMAIL_TAKEN_MESSAGE is the message returned when the email already exists.

    @param db: open database session.
    @type db: Session
    @param data: validated registration data with the email already normalized.
    @type data: UserCreate
    @return: the created user.
    @rtype: User
    @raise ConflictException: if another account already uses the email.
    """
    if user_repository.get_by_email(db, data.email) is not None:
        raise ConflictException(EMAIL_TAKEN_MESSAGE)

    user = User(name=data.name, email=data.email, password_hash=hash_password(data.password))
    try:
        return user_repository.create(db, user)
    except IntegrityError as exc:
        db.rollback()
        raise ConflictException(EMAIL_TAKEN_MESSAGE) from exc
