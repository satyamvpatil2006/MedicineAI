import pytest

from backend.ocr.engines.mock_engine import MockEngine
from backend.ocr.extraction.fields import (
    extract_all,
    extract_batch,
    extract_brand,
    extract_dosage_form,
    extract_expiry,
    extract_license,
    extract_mfg_date,
    extract_mrp,
    extract_strength,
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

def test_extract_mrp():
    assert extract_mrp(lines(["M.R.P. Rs. 223.42 per 10 tablets"])).value == 223.42
    assert extract_mrp(lines(["MRP ₹1,234.50"])).value == 1234.5
    assert extract_mrp(lines(["Rs. 0"])) is None


def test_extract_strength():
    assert extract_strength(lines(["Each film coated tablet contains: 500 mg + 125 mg"])).value == "500 mg + 125 mg"
    assert extract_strength(lines(["AUGMENTIN 625 DUO TABLET"])) is None
    assert extract_strength(lines(["500mg"])).value == "500mg"


def test_manufacturer_and_marketer_separate():
    result = extract_all(lines(["Marketed by: GSK Pharmaceuticals Ltd., Mumbai"]))
    assert result["marketed_by"].value == "GSK Pharmaceuticals Ltd."
    assert result["manufacturer"] is None

    result = extract_all(lines(["Mfd. by: Cipla Ltd., Goa"]))
    assert result["manufacturer"].value == "Cipla Ltd."
    assert result["marketed_by"] is None


def test_both_manufacturer_and_marketer():
    result = extract_all(lines(["Mfd. by: A Ltd. Marketed by: B Ltd."]))
    assert result["manufacturer"].value == "A Ltd."
    assert result["marketed_by"].value == "B Ltd."


def test_extract_license():
    assert extract_license(lines(["Mfg. Lic. No.: M/123/2010"])).value == "M/123/2010"


def test_extract_dosage_form():
    assert extract_dosage_form(lines(["TABLETS"])).value == "Tablet"


def test_empty_lines():
    result = extract_all([])
    assert all(value is None for value in result.values())


def test_ocr_typo_is_not_corrected():
    assert extract_brand(lines(["AUGMENTlN 625"])).value == "AUGMENTlN 625"