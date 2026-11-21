import pytest

from backend.ocr.extraction.dates import normalize_month_year


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("12/2027", "2027-12"),
        ("DEC 2027", "2027-12"),
        ("Dec.2027", "2027-12"),
        ("12/27", "2027-12"),
        ("2027-12", "2027-12"),
        ("JAN/25", "2025-01"),
        ("13/2027", None),
        ("", None),
        ("hello", None),
    ],
)
def test_normalize_month_year(raw, expected):
    assert normalize_month_year(raw) == expected