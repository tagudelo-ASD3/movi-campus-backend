from app.utils.geo import haversine_km
from app.utils.text import normalize_email, normalize_text


def test_normalize_text_removes_accents_and_case():
    assert normalize_text("  Parada  Usaquén Centro ") == "parada usaquen centro"


def test_normalize_email():
    assert normalize_email("  Cristian@Universidad.EDU ") == "cristian@universidad.edu"


def test_haversine_same_point_is_zero():
    assert haversine_km(4.694, -74.026, 4.694, -74.026) == 0
