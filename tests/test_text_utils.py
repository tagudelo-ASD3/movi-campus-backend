"""Tests for the text helpers used by the stop search."""

import pytest

from app.utils.text import normalize_text


def test_normalize_text_removes_accents_and_case():
    """Check that accents and capital letters are removed."""
    assert normalize_text("Cafetería PRINCIPAL") == "cafeteria principal"


def test_normalize_text_collapses_spaces():
    """Check that spaces at the ends are removed and inner spaces are reduced to one."""
    assert normalize_text("  Biblioteca   Central ") == "biblioteca central"


def test_normalize_text_keeps_plain_text():
    """Check that a text already in lowercase and without accents does not change."""
    assert normalize_text("biblioteca central") == "biblioteca central"


def test_normalize_text_gives_the_same_result_with_or_without_accents():
    """Check that two spellings of the same word give the same text, which the search relies on."""
    assert normalize_text("portería") == normalize_text("PORTERIA")


def test_normalize_text_treats_enie_as_n():
    """Check that "ñ" is searched as "n", so "Peña" and "pena" are the same for the search."""
    assert normalize_text("Peña") == "pena"


@pytest.mark.parametrize("value", ["", "   ", "\t\n"])
def test_normalize_text_returns_an_empty_text_for_blank_values(value):
    """Check that an empty or blank text gives an empty string.

    @param value: empty or blank text.
    @type value: str
    """
    assert normalize_text(value) == ""


def test_normalize_text_rejects_none():
    """Check that None is not accepted: the caller must handle a missing text first."""
    with pytest.raises(TypeError):
        normalize_text(None)