from backend.ocr.extraction.fields import Candidate
from backend.ocr.extraction.merge import merge_field


def test_only_front_has_value():
    result, warnings = merge_field(
        "batch_number",
        [Candidate("AB1234", 0.8), None],
    )
    assert result.value == "AB1234"
    assert result.confidence == 0.8
    assert warnings == []


def test_only_back_has_value():
    result, warnings = merge_field(
        "batch_number",
        [None, Candidate("AB1234", 0.9)],
    )
    assert result.value == "AB1234"
    assert result.confidence == 0.9
    assert warnings == []


def test_same_value_increases_confidence():
    result, warnings = merge_field(
        "batch_number",
        [Candidate("AB1234", 0.8), Candidate("ab1234", 0.85)],
    )
    assert result.value == "ab1234"
    assert result.confidence == 0.88
    assert warnings == []


def test_different_values_higher_confidence_wins():
    result, warnings = merge_field(
        "batch_number",
        [Candidate("AB1234", 0.7), Candidate("XY9999", 0.9)],
    )
    assert result.value == "XY9999"
    assert result.confidence == 0.9
    assert len(warnings) == 1
    assert warnings[0].field == "batch_number"


def test_both_none():
    result, warnings = merge_field(
        "batch_number",
        [None, None],
    )
    assert result is None
    assert warnings == []


def test_different_mrp_values():
    result, warnings = merge_field(
        "mrp",
        [Candidate(223.42, 0.7), Candidate(250.0, 0.9)],
    )
    assert result.value == 250.0
    assert result.confidence == 0.9
    assert len(warnings) == 1
    assert warnings[0].field == "mrp"