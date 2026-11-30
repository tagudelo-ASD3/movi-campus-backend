import unicodedata


def normalize_text(value: str) -> str:
    decomposed = unicodedata.normalize("NFD", value or "")
    without_accents = "".join(char for char in decomposed if unicodedata.category(char) != "Mn")
    return " ".join(without_accents.lower().split())


def normalize_email(email: str) -> str:
    return (email or "").strip().lower()
