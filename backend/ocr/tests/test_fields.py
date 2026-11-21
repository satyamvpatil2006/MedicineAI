import pytest

from backend.ocr.engines.mock_engine import MockEngine
from backend.ocr.extraction.fields import (
    extract_batch,
    extract_brand,
    extract_expiry,
    extract_mfg_date,
)


def lines(texts):
    return MockEngine(texts).read(None)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Batch No. AB1234", "AB1234"),
        ("B.No.: XY99Z", "XY99Z"),
        ("Batch No. MFG", None),
        ("Batch No.", "AB1234"),
    ],
)
def test_extract_batch(text, expected):
    result = extract_batch(lines([text, "AB1234"] if text == "Batch No." else [text]))
    assert (result.value if result else None) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("EXP. DATE: DEC 2027", "2027-12"),
        ("EXP 12/27", "2027-12"),
        ("EXP 13/2027", None),
    ],
)
def test_extract_expiry(text, expected):
    result = extract_expiry(lines([text]))
    assert (result.value if result else None) == expected


def test_extract_mfg_date():
    result = extract_mfg_date(lines(["MFG 01/2025 EXP 12/2027"]))
    assert result.value == "2025-01"


def test_license_number_not_mfg_date():
    result = extract_mfg_date(lines(["Mfg. Lic. No. M/05/2010"]))
    assert result is None


def test_extract_brand():
    result = extract_brand(lines(["AUGMENTIN 625 DUO", "Batch No. A1"]))
    assert result.value == "AUGMENTIN 625 DUO"