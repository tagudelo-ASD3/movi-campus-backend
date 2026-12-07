"""Text helpers: pure functions to normalize strings for searching."""

import unicodedata


def normalize_text(value: str) -> str:
    """Lowercase a text and remove accents and extra spaces.

    @param value: text to normalize.
    @type value: str
    @return: the text in lowercase, without accents and with single spaces; an empty
        or blank text gives an empty string.
    @rtype: str
    @raise TypeError: if the value is not a text, for example None. The caller must
        handle a missing text before calling this function.
    """
    decomposed = unicodedata.normalize("NFKD", value)
    without_marks = "".join(char for char in decomposed if not unicodedata.combining(char))
    return " ".join(without_marks.casefold().split())
    