import unicodedata


def normalize_text(value: str) -> str:
    """Lowercase a text and remove accents and extra spaces.

    @param value: text to normalize.
    @type value: str
    @return: the text in lowercase, without accents and with single spaces.
    @rtype: str
    """
    decomposed = unicodedata.normalize("NFKD", value)
    without_marks = "".join(char for char in decomposed if not unicodedata.combining(char))
    return " ".join(without_marks.casefold().split())