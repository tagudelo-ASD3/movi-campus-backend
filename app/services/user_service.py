"""User service: business rules for the profile of the signed in user."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions import ConflictException
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserUpdate
from app.services.auth_service import AuthService


class UserService:
    """Business rules for the profile.

    EMAIL_TAKEN_MESSAGE is the same message of the registration.

    @ivar db: database session of the request.
    @ivar users: repository used to read and save users.
    """

    EMAIL_TAKEN_MESSAGE = AuthService.EMAIL_TAKEN_MESSAGE

    def __init__(self, db: Session) -> None:
        """Create the service over a database session.

        @param db: open database session.
        @type db: Session
        """
        self.db = db
        self.users = UserRepository(db)

    def update_profile(self, user: User, data: UserUpdate) -> User:
        """Change the name and the email of the signed in user.

        @param user: signed in user, loaded in the session of the request.
        @type user: User
        @param data: new name and email, already validated and normalized.
        @type data: UserUpdate
        @return: the updated user.
        @rtype: User
        @raise ConflictException: if another account already uses the new email.
        """
        if data.email != user.email:
            other = self.users.get_by_email(data.email)
            if other is not None and other.id != user.id:
                raise ConflictException(self.EMAIL_TAKEN_MESSAGE)

        user.name = data.name
        user.email = data.email
        try:
            return self.users.update(user)
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictException(self.EMAIL_TAKEN_MESSAGE) from exc
