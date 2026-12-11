"""Application constants shared by the different layers.

MAX_PASSWORD_BYTES is the bcrypt limit: bytes after the 72nd are ignored when
hashing. MAX_NAME_LENGTH and MAX_EMAIL_LENGTH match the users and stops table columns.
MIN_JWT_SECRET_LENGTH is the shortest JWT_SECRET_KEY accepted: 32 characters,
the size of the HS256 key recommended by RFC 7518. TOKEN_ID_LENGTH is the
length of the "jti" claim of the access tokens, a UUID4 in hexadecimal.
MAX_PHOTO_BYTES is the largest profile photo accepted (2 MB) and PHOTO_URL_PREFIX
the public path where the saved photos are served.
MAX_NOTIFICATIONS_LISTED is how many notifications the inbox returns, and the
NOTIFICATION_* lengths match the notifications table columns.
EARTH_RADIUS_METERS is the mean radius of the Earth in meters, used by the
haversine formula to compute distances between coordinates.
AVERAGE_BUS_SPEED_KMH and STOP_DWELL_MINUTES estimate how long a trip takes:
the distance between the stops at the average speed of the bus, plus the time
the bus waits at each stop in between.
MAX_RECENTS is how many recent trips each user keeps, and MAX_FAVORITES
the most favorite trips one user may save.
The GOOGLE_* and APPLE_* values are where each provider publishes the public
keys of its ID tokens and the issuers that those tokens may have.
"""

MIN_PASSWORD_LENGTH = 6
MAX_PASSWORD_BYTES = 72
MAX_NAME_LENGTH = 120
MAX_EMAIL_LENGTH = 255
MIN_JWT_SECRET_LENGTH = 32
TOKEN_ID_LENGTH = 32
MAX_PHOTO_BYTES = 2 * 1024 * 1024
UPLOADS_URL_PATH = "/uploads"
PHOTO_URL_PREFIX = f"{UPLOADS_URL_PATH}/photos/"
MAX_NOTIFICATIONS_LISTED = 30
NOTIFICATION_TYPE_LENGTH = 20
NOTIFICATION_TITLE_LENGTH = 120
NOTIFICATION_MESSAGE_LENGTH = 500
EARTH_RADIUS_METERS = 6_371_000
AVERAGE_BUS_SPEED_KMH = 20
STOP_DWELL_MINUTES = 1
MAX_RECENTS = 10
MAX_FAVORITES = 50

GOOGLE_JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_ISSUERS = ("accounts.google.com", "https://accounts.google.com")
APPLE_JWKS_URL = "https://appleid.apple.com/auth/keys"
APPLE_ISSUERS = ("https://appleid.apple.com",)
