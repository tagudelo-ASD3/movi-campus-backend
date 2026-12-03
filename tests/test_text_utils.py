"""Tests for the text helpers used by the stop search."""

from app.utils.text import normalize_text


def test_normalize_text_removes_accents_and_case():
    assert normalize_text("Cafetería PRINCIPAL") == "cafeteria principal"


def test_normalize_text_collapses_spaces():
    assert normalize_text("  Biblioteca   Central ") == "biblioteca central"


def test_normalize_text_keeps_plain_text():
    assert normalize_text("portería") == normalize_text("PORTERIA")
