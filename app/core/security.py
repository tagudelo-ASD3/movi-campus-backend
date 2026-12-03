"""Password hashing helpers based on bcrypt."""

import bcrypt


class PasswordHasher:
    """Hash passwords with bcrypt so they are never stored in plain text."""

    @staticmethod
    def hash(password: str) -> str:
        """Hash a plain password with bcrypt and a random salt.

        @param password: plain password typed by the user.
        @type password: str
        @return: bcrypt hash ready to be stored in the database.
        @rtype: str
        """
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
