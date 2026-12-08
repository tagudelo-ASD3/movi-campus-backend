"""Security helpers: bcrypt password hashing and JWT access tokens."""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import settings
from app.core.constants import MAX_PASSWORD_BYTES


class PasswordHasher:
    """Hash and check passwords with bcrypt so they are never stored in plain text."""

    @staticmethod
    def hash(password: str) -> str:
        """Hash a plain password with bcrypt and a random salt.

        @param password: plain password typed by the user.
        @type password: str
        @return: bcrypt hash ready to be stored in the database.
        @rtype: str
        """
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    @staticmethod
    def verify(password: str, password_hash: str) -> bool:
        """Check a plain password against a stored bcrypt hash.

        A password longer than MAX_PASSWORD_BYTES never matches: bcrypt ignores
        the bytes after the 72nd, so without this rule the stored password plus
        any extra text would also be accepted. A stored value that is not a
        valid bcrypt hash does not match either.

        @param password: plain password typed by the user.
        @type password: str
        @param password_hash: bcrypt hash saved in the database.
        @type password_hash: str
        @return: True if the password matches the hash.
        @rtype: bool
        """
        password_bytes = password.encode("utf-8")
        if len(password_bytes) > MAX_PASSWORD_BYTES:
            return False
        try:
            return bcrypt.checkpw(password_bytes, password_hash.encode("utf-8"))
        except ValueError:
            return False


class TokenManager:
    """Create signed JWT access tokens for the users that sign in."""

    @staticmethod
    def create_access_token(user_id: int) -> str:
        """Create a token signed with JWT_SECRET_KEY that expires after ACCESS_TOKEN_EXPIRE_MINUTES.

        @param user_id: identifier of the user, saved in the "sub" claim.
        @type user_id: int
        @return: encoded JWT.
        @rtype: str
        """
        now = datetime.now(timezone.utc)
        payload = {
            "sub": str(user_id),
            "iat": now,
            "exp": now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        }
        return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
