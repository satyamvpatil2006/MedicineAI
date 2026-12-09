from backend.verification.comparator import compare_to_reference
from backend.verification.rules import run_rules
from backend.verification.scoring import score_evidence


def verify(ocr: dict, candidate: dict | None, vision: dict | None = None) -> dict:
    fields = ocr.get("extracted_fields", {})
    evidence = run_rules(fields, ocr.get("codes", {}), vision)
    evidence += compare_to_reference(fields, candidate)
    return score_evidence(evidence)
