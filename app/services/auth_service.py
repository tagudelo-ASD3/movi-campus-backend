"""Authentication service: business rules for creating accounts."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import PasswordHasher
from app.exceptions import ConflictException
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate


class AuthService:
    """Business rules for the user accounts.

    EMAIL_TAKEN_MESSAGE is the message returned when the email already exists.

    @ivar db: database session of the request.
    @ivar users: repository used to read and save users.
    """

    EMAIL_TAKEN_MESSAGE = "El correo ya está registrado"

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
