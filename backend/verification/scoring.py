"""Turn evidence into a screening result. Never claims authenticity."""

WEIGHTS = {
    "concern": 2.0,
    "mismatch": 2.0,
    "warning": 1.0,
    "partial": 0.5,
}
GOOD = {"ok", "match"}


def score_evidence(evidence: list[dict]) -> dict:
    checked = [e for e in evidence if e["outcome"] != "not_checked"]
    risk_points = sum(WEIGHTS.get(e["outcome"], 0.0) for e in checked)
    max_points = 2.0 * len(checked) or 1.0
    ratio = risk_points / max_points

    hard_flag = any(e["outcome"] in {"concern", "mismatch"} for e in checked)

    if not checked:
        level = "insufficient_evidence"
    elif ratio >= 0.35 or sum(e["outcome"] in {"concern", "mismatch"} for e in checked) >= 2:
        level = "high_concern"
    elif hard_flag or ratio >= 0.15:
        level = "needs_review"
    else:
        level = "low_concern"

    return {
        "risk_level": level,
        "risk_score": round(ratio, 3),
        "checks_run": len(checked),
        "checks_passed": sum(e["outcome"] in GOOD for e in checked),
        "evidence": evidence,
        "disclaimer": (
            "AI screening only. This is not laboratory or manufacturer "
            "authentication; confirm with a pharmacist or the manufacturer."
        ),
    }
