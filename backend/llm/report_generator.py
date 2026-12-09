"""Final user-facing report. Uses Gemini when configured, otherwise a
deterministic summary built from the same evidence."""
import json
import os

import httpx

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

LEVEL_TEXT = {
    "low_concern": "No major concerns were found in the checks that could be run.",
    "needs_review": "Some checks need review. Please verify with a pharmacist.",
    "high_concern": "Several checks raised concerns. Do not use this medicine until a pharmacist or the manufacturer confirms it.",
    "insufficient_evidence": "There was not enough readable information to screen this medicine.",
}


def _template(ocr, candidate, verification) -> str:
    fields = {k: v["value"] for k, v in ocr.get("extracted_fields", {}).items() if v.get("value")}
    lines = [LEVEL_TEXT.get(verification["risk_level"], ""), ""]
    if candidate:
        lines.append(
            "Closest database match: "
            f"{candidate.get('brand_name') or candidate.get('primary_ingredient')}"
            f" ({candidate.get('manufacturer') or 'unknown manufacturer'})."
        )
    if fields:
        lines.append("Read from label: " + ", ".join(f"{k.replace('_', ' ')} = {v}" for k, v in fields.items()) + ".")
    issues = [e for e in verification["evidence"] if e["outcome"] in {"concern", "mismatch", "warning"}]
    if issues:
        lines.append("")
        lines.append("Points to check:")
        lines += [f"- {e['label']}: {e['detail']}" for e in issues]
    lines += ["", verification["disclaimer"]]
    return "\n".join(l for l in lines)


def generate_report(ocr: dict, candidate: dict | None, verification: dict, vision: dict | None = None) -> dict:
    fallback = _template(ocr, candidate, verification)
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return {"source": "template", "text": fallback}

    payload = {
        "label_fields": ocr.get("extracted_fields"),
        "best_database_match": {k: v for k, v in (candidate or {}).items() if k != "search_text"},
        "visual_observations": vision,
        "verification": verification,
    }
    prompt = (
        "Write a short, plain-language medicine screening report (under 200 words) for a "
        "member of the public using ONLY the JSON below. Mention concerns clearly. "
        "Never say the medicine is genuine, authentic or safe; say this is an AI screening "
        "and must be confirmed by a pharmacist or the manufacturer.\n\n"
        + json.dumps(payload, default=str)
    )
    try:
        r = httpx.post(
            GEMINI_URL.format(model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash")),
            headers={"x-goog-api-key": key},
            json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.2}},
            timeout=60.0,
        )
        r.raise_for_status()
        text = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        if text:
            return {"source": "gemini", "text": text + "\n\n" + verification["disclaimer"]}
    except (httpx.HTTPError, KeyError, IndexError, ValueError):
        pass
    return {"source": "template", "text": fallback}
