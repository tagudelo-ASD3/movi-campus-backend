"""User model: MoviCampus accounts that sign in with email and password."""

from sqlalchemy import Column, DateTime, Integer, String, func

from app.core.constants import MAX_EMAIL_LENGTH, MAX_NAME_LENGTH
from app.core.database import Base


class User(Base):
    """A MoviCampus account.

    @ivar id: user identifier.
    @ivar name: full name shown in the profile.
    @ivar email: email in lowercase and without spaces; it is unique.
    @ivar password_hash: bcrypt hash of the password; the plain password is never stored.
    @ivar created_at: date and time when the account was created.
    """

    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    name = Column(String(MAX_NAME_LENGTH), nullable=False)
    email = Column(String(MAX_EMAIL_LENGTH), nullable=False, unique=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
