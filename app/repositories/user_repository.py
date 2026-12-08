"""User repository: database access for the users table."""

from typing import Optional

from sqlalchemy.orm import Session

from app.models.user import User


class UserRepository:
    """Read and write users in the database.

    @ivar db: database session used by every query.
    """

    def __init__(self, db: Session) -> None:
        """Create the repository over a database session.

        @param db: open database session.
        @type db: Session
        """
        self.db = db

    def get_by_id(self, user_id: int) -> Optional[User]:
        """Find a user by id.

        @param user_id: identifier of the user.
        @type user_id: int
        @return: the user found, or None if there is no user with that id.
        @rtype: Optional[User]
        """
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> Optional[User]:
        """Find a user by email.

        @param email: normalized email to search.
        @type email: str
        @return: the user found, or None if there is no user with that email.
        @rtype: Optional[User]
        """
        return self.db.query(User).filter(User.email == email).one_or_none()

    def create(self, user: User) -> User:
        """Save a new user and confirm the transaction.

        @param user: user to save.
        @type user: User
        @return: the saved user with its id and creation date.
        @rtype: User
        @raise sqlalchemy.exc.IntegrityError: if the email already exists in the database.
        """
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def update(self, user: User) -> User:
        """Confirm the changes made to a user of this session.

        @param user: user already loaded in the session, with its new values.
        @type user: User
        @return: the same user, reloaded from the database.
        @rtype: User
        @raise sqlalchemy.exc.IntegrityError: if the new email already exists in the database.
        """
        self.db.commit()
        self.db.refresh(user)
        return user
