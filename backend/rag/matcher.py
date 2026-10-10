
import re

from .retriever import search_medicines


def normalize_text(value):
    """Normalize text for basic, case-insensitive comparison."""
    if value is None:
        return ""

    text = str(value).lower().strip()

    # Treat common spelling variants as equivalent.
    text = text.replace("amoxycillin", "amoxicillin")

    text = re.sub(r"[^a-z0-9.]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def ingredient_signature(value):
    """
    Parse entries such as:
    'Amoxycillin 500mg; Clavulanic Acid 125mg'

    Returns a set of (ingredient, strength, unit) tuples.
    """
    if not value:
        return set()

    if isinstance(value, (list, tuple)):
        value = "; ".join(str(item) for item in value)

    signature = set()

    for part in str(value).split(";"):
        part = part.strip()

        match = re.match(
            r"^(.*?)\s+(\d+(?:\.\d+)?)\s*"
            r"(mcg|micrograms?|mg|g|ml|iu|units?)\b",
            part,
            re.IGNORECASE,
        )

        if not match:
            continue

        ingredient = normalize_text(match.group(1))
        amount = str(float(match.group(2))).rstrip("0").rstrip(".")
        unit = match.group(3).lower()

        if unit.startswith("microgram") or unit == "mcg":
            unit = "mcg"
        elif unit in ("unit", "units"):
            unit = "unit"

        signature.add((ingredient, amount, unit))

    return signature


def match_medicines(
    query,
    top_k=20,
    expected_brand=None,
    expected_ingredients=None,
    expected_manufacturer=None,
    expected_dosage_form=None,
):
    """
    Retrieve candidates with RAG, then rerank using supplied
    structured fields.

    These comparisons support product identification only.
    They do not establish medicine authenticity.
    """
    candidates = search_medicines(query, top_k=top_k)

    expected_brand_norm = normalize_text(expected_brand)
    expected_manufacturer_norm = normalize_text(expected_manufacturer)
    expected_form_norm = normalize_text(expected_dosage_form)

    expected_signature = ingredient_signature(expected_ingredients)

    results = []

    for candidate in candidates:
        brand = normalize_text(candidate.get("brand_name"))
        manufacturer = normalize_text(candidate.get("manufacturer"))
        dosage_form = normalize_text(candidate.get("dosage_form"))

        candidate_signature = ingredient_signature(
            candidate.get("active_ingredients")
        )

        similarity = float(candidate.get("similarity_score") or 0)
        score = similarity * 10

        checks = {}
        conflicts = []

        # Brand comparison
        if expected_brand_norm:
            if brand == expected_brand_norm:
                checks["brand"] = "match"
                score += 5
            elif (
                expected_brand_norm in brand
                or brand in expected_brand_norm
            ):
                checks["brand"] = "partial"
                score += 2
            else:
                checks["brand"] = "different"
                conflicts.append("Brand differs")
                score -= 3

        # Ingredient names AND strengths comparison
        if expected_signature:
            if candidate_signature == expected_signature:
                checks["ingredients_and_strengths"] = "match"
                score += 8
            else:
                expected_names = {
                    item[0] for item in expected_signature
                }
                candidate_names = {
                    item[0] for item in candidate_signature
                }

                if expected_names == candidate_names:
                    checks["ingredients_and_strengths"] = (
                        "strength_or_details_differ"
                    )
                    conflicts.append(
                        "Ingredient strengths or details differ"
                    )
                    score -= 8
                else:
                    checks["ingredients_and_strengths"] = "different"
                    conflicts.append("Ingredients differ")
                    score -= 8

        # Manufacturer comparison
        if expected_manufacturer_norm:
            if manufacturer == expected_manufacturer_norm:
                checks["manufacturer"] = "match"
                score += 2
            elif (
                expected_manufacturer_norm in manufacturer
                or manufacturer in expected_manufacturer_norm
            ):
                checks["manufacturer"] = "partial"
                score += 1
            else:
                checks["manufacturer"] = "different"
                conflicts.append("Manufacturer differs")
                score -= 2

        # Dosage form comparison
        if expected_form_norm:
            if dosage_form == expected_form_norm:
                checks["dosage_form"] = "match"
                score += 2
            elif (
                expected_form_norm in dosage_form
                or dosage_form in expected_form_norm
            ):
                checks["dosage_form"] = "partial"
                score += 1
            else:
                checks["dosage_form"] = "different"
                conflicts.append("Dosage form differs")
                score -= 2

        # This is a candidate-identification status, NOT authenticity.
        if conflicts:
            status = "conflict_found"
        elif checks and all(value == "match" for value in checks.values()):
            status = "structured_fields_match"
        else:
            status = "needs_review"

        result = dict(candidate)
        result["matching_score"] = round(score, 4)
        result["field_checks"] = checks
        result["conflicts"] = conflicts
        result["match_status"] = status

        results.append(result)

    results.sort(
        key=lambda item: item["matching_score"],
        reverse=True,
    )

    return results
