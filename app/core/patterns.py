"""Regular expressions used to validate the data sent by the users."""

import re

EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
WHITESPACE_PATTERN = re.compile(r"\s")
