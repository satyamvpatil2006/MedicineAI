import re

MONTHS = {
    m: i
    for i, m in enumerate(
        [
            "JAN", "FEB", "MAR", "APR", "MAY", "JUN",
            "JUL", "AUG", "SEP", "OCT", "NOV", "DEC",
        ],
        start=1,
    )
}


def _year(text: str) -> int:
    y = int(text)
    return y if len(text) == 4 else 2000 + y


def normalize_month_year(raw: str) -> str | None:
    """Convert supported expiry formats into YYYY-MM."""
    s = raw.strip().upper()

    if m := re.fullmatch(r"(\d{4})\s*[/\-.]\s*(\d{1,2})", s):
        year, month = int(m[1]), int(m[2])

    elif m := re.fullmatch(r"(\d{1,2})\s*[/\-. ]\s*(\d{2}|\d{4})", s):
        month, year = int(m[1]), _year(m[2])

    elif m := re.fullmatch(r"([A-Z]{3,9})\.?\s*[/\-. ]?\s*(\d{2}|\d{4})", s):
        month, year = MONTHS.get(m[1][:3]), _year(m[2])
        if month is None:
            return None

    else:
        return None

    return f"{year:04d}-{month:02d}" if 1 <= month <= 12 else None