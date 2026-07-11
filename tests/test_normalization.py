import pytest

from fuel_ticket_verifier.normalization import normalize_date, normalize_mileage


@pytest.mark.parametrize("raw, expected", [
    ("445418", "445418"),
    ("445.418", "445418"),
    ("300,046", "300046"),
    ("00445418", "445418"),
    ("  445418  ", "445418"),
])
def test_normalize_mileage(raw, expected):
    assert normalize_mileage(raw) == expected


def test_normalize_mileage_non_numeric_returns_stripped_input():
    assert normalize_mileage("  n/a  ") == "n/a"


@pytest.mark.parametrize("raw, expected", [
    ("2026/01/01", "2026-01-01"),
    ("01/01/2026", "2026-01-01"),
    ("2026-01-01", "2026-01-01"),
    ("2026/01/31", "2026-01-31"),
])
def test_normalize_date(raw, expected):
    assert normalize_date(raw) == expected


def test_normalize_date_invalid_returns_stripped_input():
    assert normalize_date("not-a-date") == "not-a-date"


def test_normalize_date_agrees_across_formats():
    assert normalize_date("2026/01/15") == normalize_date("15/01/2026") == normalize_date("2026-01-15")
