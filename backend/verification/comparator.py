"""Compare label (OCR) fields against the best reference-data candidate.

The RAG matcher already compares brand / ingredients / manufacturer /
dosage form; this turns those results (plus MRP) into evidence items.
"""

FIELD_LABELS = {
    "brand": "Brand name",
    "ingredients_and_strengths": "Ingredients and strengths",
    "manufacturer": "Manufacturer",
    "dosage_form": "Dosage form",
}


def _to_float(value):
    try:
        return float(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def compare_to_reference(fields: dict, candidate: dict | None) -> list[dict]:
    """Return evidence items: {id, label, outcome, detail}.

    outcome: match | partial | mismatch | not_checked
    """
    if not candidate:
        return [{
            "id": "reference_match",
            "label": "Reference database match",
            "outcome": "not_checked",
            "detail": "No reference medicine was available to compare against.",
        }]

    items = []
    outcome_map = {
        "match": "match",
        "partial": "partial",
        "different": "mismatch",
        "strength_or_details_differ": "mismatch",
    }

    checks = candidate.get("field_checks") or {}
    for key, label in FIELD_LABELS.items():
        if key in checks:
            items.append({
                "id": f"compare_{key}",
                "label": label,
                "outcome": outcome_map.get(checks[key], "partial"),
                "detail": f"Label vs reference: {checks[key].replace('_', ' ')}.",
            })
        else:
            items.append({
                "id": f"compare_{key}",
                "label": label,
                "outcome": "not_checked",
                "detail": "Not read from the label.",
            })

    mrp = _to_float((fields.get("mrp") or {}).get("value"))
    ref_price = _to_float(candidate.get("price_inr"))
    if mrp is not None and ref_price:
        ratio = mrp / ref_price
        if ratio > 1.5 or ratio < 0.5:
            items.append({
                "id": "compare_price",
                "label": "MRP",
                "outcome": "mismatch",
                "detail": f"Label MRP {mrp:g} differs a lot from reference price {ref_price:g}.",
            })
        else:
            items.append({
                "id": "compare_price",
                "label": "MRP",
                "outcome": "match",
                "detail": f"Label MRP {mrp:g} is close to reference price {ref_price:g}.",
            })
    else:
        items.append({
            "id": "compare_price",
            "label": "MRP",
            "outcome": "not_checked",
            "detail": "MRP or reference price unavailable.",
        })

    return items
