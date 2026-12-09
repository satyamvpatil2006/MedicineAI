def parse_money(raw: str) -> float | None:
    try:
        value = round(float(raw.replace(",", "")), 2)
    except ValueError:
        return None
    return value if 0 < value < 100000 else None