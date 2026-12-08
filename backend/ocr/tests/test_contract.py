
import json
import re
from pathlib import Path

import pytest

from backend.ocr.schemas import ExtractedFields, ScanResult

MOCK_DIR = Path(__file__).resolve().parents[1] / "mock_data"
FIELDS = list(ExtractedFields.model_fields)


@pytest.mark.parametrize("name", ["success", "partial", "failed"])
def test_mock_files_follow_contract(name):
    data = json.loads(
        (MOCK_DIR / f"{name}.json").read_text(encoding="utf-8")
    )

    result = ScanResult.model_validate(data)

    assert set(data["extracted_fields"]) == set(FIELDS)

    for field_name in FIELDS:
        field = getattr(result.extracted_fields, field_name)

        if field.value is None:
            assert field.confidence == 0.0

    for field_name in ("manufacturing_date", "expiry_date"):
        value = getattr(result.extracted_fields, field_name).value
        assert value is None or re.fullmatch(
            r"\d{4}-(0[1-9]|1[0-2])", value
        )


def test_null_value_forces_zero_confidence():
    from backend.ocr.schemas import TextField

    assert TextField(value=None, confidence=0.9).confidence == 0.0
