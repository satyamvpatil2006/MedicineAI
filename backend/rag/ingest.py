
import ast
from pathlib import Path

import pandas as pd


DEFAULT_CSV_PATH = (
    Path(__file__).resolve().parents[2]
    / "backend"
    / "data"
    / "raw"
    / "indian_pharma_data.csv"
)


def clean_value(value):
    """Convert a CSV value into clean text or None."""
    if value is None:
        return None

    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass

    text = str(value).strip()

    if not text or text.lower() in {"nan", "none", "null"}:
        return None

    return text


def format_active_ingredients(raw_value):
    """Convert the active_ingredients column into readable text."""
    raw_text = clean_value(raw_value)

    if not raw_text:
        return None

    try:
        parsed = ast.literal_eval(raw_text)
    except (ValueError, SyntaxError):
        # Preserve the original text if parsing fails.
        return raw_text

    if not isinstance(parsed, list):
        return raw_text

    parts = []

    for ingredient in parsed:
        if isinstance(ingredient, dict):
            name = clean_value(ingredient.get("name"))
            strength = clean_value(ingredient.get("strength"))

            if name and strength:
                parts.append(f"{name} {strength}")
            elif name:
                parts.append(name)
            elif strength:
                parts.append(strength)

        elif isinstance(ingredient, str):
            parts.append(ingredient.strip())

    return "; ".join(parts) if parts else raw_text


def build_search_text(record):
    """Create the text that BGE will embed for a medicine."""
    fields = [
        ("Brand", record.get("brand_name")),
        ("Manufacturer", record.get("manufacturer")),
        ("Dosage form", record.get("dosage_form")),
        ("Primary ingredient", record.get("primary_ingredient")),
        ("Primary strength", record.get("primary_strength")),
        ("Active ingredients", record.get("active_ingredients_text")),
        ("Therapeutic class", record.get("therapeutic_class")),
        ("Pack size", record.get("pack_size")),
        ("Pack unit", record.get("pack_unit")),
        ("Packaging", record.get("packaging_raw")),
    ]

    parts = [
        f"{label}: {value}"
        for label, raw_value in fields
        if (value := clean_value(raw_value))
    ]

    return "\n".join(parts)


def clean_record(row):
    """Convert one CSV row into a normalized medicine record."""
    record = {
        "product_id": clean_value(row.get("product_id")),
        "brand_name": clean_value(row.get("brand_name")),
        "manufacturer": clean_value(row.get("manufacturer")),
        "price_inr": clean_value(row.get("price_inr")),
        "is_discontinued": clean_value(row.get("is_discontinued")),
        "dosage_form": clean_value(row.get("dosage_form")),
        "pack_size": clean_value(row.get("pack_size")),
        "pack_unit": clean_value(row.get("pack_unit")),
        "num_active_ingredients": clean_value(
            row.get("num_active_ingredients")
        ),
        "primary_ingredient": clean_value(
            row.get("primary_ingredient")
        ),
        "primary_strength": clean_value(row.get("primary_strength")),
        "active_ingredients_text": format_active_ingredients(
            row.get("active_ingredients")
        ),
        "therapeutic_class": clean_value(row.get("therapeutic_class")),
        "packaging_raw": clean_value(row.get("packaging_raw")),
        "manufacturer_raw": clean_value(row.get("manufacturer_raw")),
    }

    # Skip rows that cannot identify a medicine meaningfully.
    if not record["brand_name"] and not record["primary_ingredient"]:
        return None

    record["search_text"] = build_search_text(record)

    if not record["search_text"]:
        return None

    return record


def iter_clean_records(csv_path=DEFAULT_CSV_PATH, chunksize=1000):
    """Read and clean the CSV without loading the entire file at once."""
    csv_path = Path(csv_path)

    if not csv_path.exists():
        raise FileNotFoundError(f"Medicine CSV not found: {csv_path}")

    for chunk in pd.read_csv(
        csv_path,
        chunksize=chunksize,
        dtype=str,
        keep_default_na=False,
        on_bad_lines="warn",
    ):
        for _, row in chunk.iterrows():
            record = clean_record(row)

            if record is not None:
                yield record
