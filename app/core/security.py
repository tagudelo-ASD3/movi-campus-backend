"""Password hashing helpers based on bcrypt."""

import bcrypt


def hash_password(password: str) -> str:
    """Hash a plain password with bcrypt and a random salt.

    @param password: plain password typed by the user.
    @type password: str
    @return: bcrypt hash ready to be stored in the database.
    @rtype: str
    """
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
