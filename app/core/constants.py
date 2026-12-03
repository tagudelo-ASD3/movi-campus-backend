"""Application constants shared by the different layers.

MAX_PASSWORD_BYTES is the bcrypt limit: bytes after the 72nd are ignored when
hashing. MAX_NAME_LENGTH and MAX_EMAIL_LENGTH match the users table columns.
"""

MIN_PASSWORD_LENGTH = 6
MAX_PASSWORD_BYTES = 72
MAX_NAME_LENGTH = 120
MAX_EMAIL_LENGTH = 255
