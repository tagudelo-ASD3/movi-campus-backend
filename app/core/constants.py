"""Application constants shared by the different layers.

MAX_PASSWORD_BYTES is the bcrypt limit: bytes after the 72nd are ignored when
hashing. MAX_NAME_LENGTH and MAX_EMAIL_LENGTH match the users table columns.
MIN_JWT_SECRET_LENGTH is the shortest JWT_SECRET_KEY accepted: 32 characters,
the size of the HS256 key recommended by RFC 7518.
"""

MIN_PASSWORD_LENGTH = 6
MAX_PASSWORD_BYTES = 72
MAX_NAME_LENGTH = 120
MAX_EMAIL_LENGTH = 255
MIN_JWT_SECRET_LENGTH = 32
