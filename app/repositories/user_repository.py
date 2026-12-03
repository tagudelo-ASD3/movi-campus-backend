"""User repository: database access for the users table."""

from typing import Optional

from sqlalchemy.orm import Session

from app.models.user import User


def get_by_email(db: Session, email: str) -> Optional[User]:
    """Find a user by email.

    @param db: open database session.
    @type db: Session
    @param email: normalized email to search.
    @type email: str
    @return: the user found, or None if there is no user with that email.
    @rtype: Optional[User]
    """
    return db.query(User).filter(User.email == email).one_or_none()


def create(db: Session, user: User) -> User:
    """Save a new user and confirm the transaction.

    @param db: open database session.
    @type db: Session
    @param user: user to save.
    @type user: User
    @return: the saved user with its id and creation date.
    @rtype: User
    @raise sqlalchemy.exc.IntegrityError: if the email already exists in the database.
    """
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
