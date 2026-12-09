
import re
from dataclasses import dataclass

from backend.ocr.engines.base import OCRLine
from backend.ocr.extraction import patterns as p
from backend.ocr.extraction.dates import normalize_month_year
from backend.ocr.extraction.money import parse_money


@dataclass
class Candidate:
    value: str | float
    confidence: float


NON_BRAND_WORDS = re.compile(
    r"\b(warning|caution|dosage|composition|contains|each|"
    r"storage|store|protect|temperature|children|physician|"
    r"prescribed|daily dose|side effects|manufactured|marketed|"
    r"expiry|expires|batch|lot|mfg|mfd|mrp|licence|license|"
    r"excipients|inclusive|taxes|tablet|tablets|capsule|"
    r"capsules|ingredients|per strip|keep out|address)\b",
    re.IGNORECASE,
)

COMPANY_WORDS = re.compile(
    r"\b(pvt|private|limited|ltd|laboratories|laboratory|"
    r"pharmaceuticals|pharma|industries|healthcare|"
    r"corporation|corp|inc)\b",
    re.IGNORECASE,
)

LEGAL_COMPANY_WORDS = re.compile(
    r"\b(pvt|private|limited|ltd|inc|corporation|corp)\b",
    re.IGNORECASE,
)

ADDRESS_WORDS = re.compile(
    r"\b(India|Haryana|Karnataka|Maharashtra|Gurugram|"
    r"Gurgaon|Baddi|Solan|Bengaluru|Mumbai|Delhi|"
    r"Plot|Road|Street|Sector|District|Dist)\b",
    re.IGNORECASE,
)

ADDRESS_PIN_RE = re.compile(r"\b\d{6}\b")

COMPOSITION_CONTEXT = re.compile(
    r"(?:each\b.{0,50}?\bcontains|composition|"
    r"active ingredients?|contains)\s*:?\s*",
    re.IGNORECASE,
)

PRICE_RE = re.compile(
    r"(?<!\d)(\d{1,5}(?:,\d{3})*(?:\.\d{1,2})?)(?!\d)"
)

MRP_CONTEXT = re.compile(
    r"\bM\s*\.?\s*(?:L\s*\.?\s*)?R\s*\.?\s*P\s*\.?",
    re.IGNORECASE,
)

COMPANY_STOP = re.compile(
    r"\b(batch|lot|mfg|mfd|manufactured|marketed|"
    r"expiry|expires|mrp|licence|license|dosage|"
    r"composition|warning|storage)\b",
    re.IGNORECASE,
)

GENERIC_REJECT = re.compile(
    r"\b(each|contains|tablet|tablets|capsule|capsules|"
    r"composition|mfg|mfd|batch|expiry|exp|mrp|dosage|"
    r"storage|excipients?|warning|manufactured|"
    r"marketed|licence|license|inclusive|taxes)\b",
    re.IGNORECASE,
)


def search_windows(lines: list[OCRLine], regex):
    for i, line in enumerate(lines):
        nxt = lines[i + 1] if i + 1 < len(lines) else None
        text = line.text + (" " + nxt.text if nxt else "")

        for match in regex.finditer(text):
            confidence = line.confidence

            if nxt and match.end() > len(line.text):
                confidence = min(confidence, nxt.confidence)

            yield match, confidence


def _better(best: Candidate | None, new: Candidate) -> Candidate:
    return new if best is None or new.confidence > best.confidence else best


def _clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip(" \t\r\n,:;|.-")


def _alpha_ratio(value: str) -> float:
    return sum(char.isalpha() for char in value) / max(len(value), 1)


def extract_batch(lines):
    best = None

    for match, confidence in search_windows(lines, p.BATCH_RE):
        value = _clean_text(match.group("val"))

        if re.search(r"\d", value):
            best = _better(best, Candidate(value, confidence))

    return best


def _extract_date(lines, regex):
    best = None

    for match, confidence in search_windows(lines, regex):
        for token in p.DATE_TOKEN_RE.finditer(match.group("tail")):
            value = normalize_month_year(token.group(0))

            if value:
                best = _better(best, Candidate(value, confidence))
                break

    return best


def extract_expiry(lines):
    return _extract_date(lines, p.EXP_RE)


def extract_mfg_date(lines):
    return _extract_date(lines, p.MFG_RE)


def extract_brand(lines):
    candidates = []

    for line in lines:
        value = _clean_text(line.text)

        if len(value) < 3 or line.bbox is None:
            continue

        if _alpha_ratio(value) < 0.55:
            continue

        if NON_BRAND_WORDS.search(value):
            continue

        if COMPANY_WORDS.search(value):
            continue

        if ADDRESS_WORDS.search(value) or ADDRESS_PIN_RE.search(value):
            continue

        if p.STRENGTH_RE.search(value):
            continue

        if re.search(r"\b\d{4,}\b", value):
            continue

        height = line.bbox[3] - line.bbox[1]

        if height <= 0:
            continue

        # Prefer prominent product names and names containing a number.
        score = height * max(line.confidence, 0.05)

        if re.search(r"\d", value):
            score *= 1.35

        if len(value) >= 7:
            score *= 1.1

        candidates.append((score, line))

    if not candidates:
        return None

    _, selected = max(candidates, key=lambda item: item[0])

    return Candidate(
        _clean_text(selected.text),
        round(selected.confidence * 0.85, 2),
    )


def extract_mrp(lines):
    # First try direct label-based extraction.
    for regex in (p.MRP_LABEL_RE, p.MRP_RS_RE):
        best = None

        for match, confidence in search_windows(lines, regex):
            value = parse_money(match.group("num"))

            if value is not None:
                best = _better(
                    best,
                    Candidate(value, confidence),
                )

        if best is not None:
            return best

    # Find the MRP label and inspect nearby prices.
    candidates = []

    for index, line in enumerate(lines):
        if not MRP_CONTEXT.search(line.text):
            continue

        for nearby_index in range(
            max(0, index - 3),
            min(len(lines), index + 4),
        ):
            nearby = lines[nearby_index]

            for match in PRICE_RE.finditer(nearby.text):
                raw = match.group(1)

                # Prefer decimal prices such as 58.00.
                # Avoid selecting date years such as 2026.
                if "." not in raw:
                    continue

                value = parse_money(raw)

                if value is None:
                    continue

                distance = abs(nearby_index - index)
                confidence = min(
                    line.confidence,
                    nearby.confidence,
                )

                score = confidence - (distance * 0.1)

                candidates.append(
                    (score, value, confidence)
                )

    if candidates:
        _, value, confidence = max(
            candidates,
            key=lambda item: item[0],
        )

        return Candidate(
            value,
            round(confidence * 0.9, 2),
        )

    return None


def extract_strength(lines):
    best = None

    for line in lines:
        for match in p.STRENGTH_RE.finditer(line.text):
            bonus = 1.0 if "+" in match.group(0) else 0.9

            best = _better(
                best,
                Candidate(
                    match.group(0).strip(),
                    line.confidence * bonus,
                ),
            )

    return best


def extract_dosage_form(lines):
    for line in lines:
        match = p.FORM_RE.search(line.text)

        if match:
            return Candidate(
                p.FORMS[match.group(1).lower()],
                round(line.confidence * 0.9, 2),
            )

    return None


def _valid_generic(value: str) -> bool:
    value = _clean_text(value)

    if len(value) < 3:
        return False

    if GENERIC_REJECT.search(value):
        return False

    if COMPANY_WORDS.search(value):
        return False

    if ADDRESS_WORDS.search(value):
        return False

    if _alpha_ratio(value) < 0.65:
        return False

    if re.fullmatch(r"[\d\s./-]+", value):
        return False

    return True


def _ingredient_value(raw: str) -> str | None:
    value = _clean_text(raw)

    # Remove strength and everything following it.
    strength_match = p.STRENGTH_RE.search(value)

    if strength_match:
        value = value[:strength_match.start()]

    value = re.sub(
        r"\b(?:IP|BP|USP)\b",
        "",
        value,
        flags=re.IGNORECASE,
    )

    value = _clean_text(value)

    if not _valid_generic(value):
        return None

    return value


def extract_generic(lines):
    # Use labelled matches only when their values look like ingredients.
    best = None

    for match, confidence in search_windows(lines, p.GENERIC_RE):
        value = _ingredient_value(match.group("val"))

        if value:
            best = _better(
                best,
                Candidate(value, round(confidence * 0.85, 2)),
            )

    if best is not None:
        return best

    # Find ingredients following composition/contains headings.
    for index, line in enumerate(lines):
        match = COMPOSITION_CONTEXT.search(line.text)

        if not match:
            continue

        candidates = []

        remainder = line.text[match.end():].strip()

        if remainder:
            candidates.append((remainder, line.confidence))

        # Skip intervening date, strength and packaging labels.
        for following in lines[index + 1:index + 8]:
            candidates.append((following.text, following.confidence))

        for raw, confidence in candidates:
            value = _ingredient_value(raw)

            if value:
                return Candidate(value, round(confidence * 0.8, 2))

    return None


def _clean_company(tail: str) -> str | None:
    tail = COMPANY_STOP.split(tail)[0]

    # Remove address details after the company name.
    tail = tail.split(",")[0]
    tail = tail.strip(" :;|")

    if len(tail) < 5:
        return None

    if not COMPANY_WORDS.search(tail):
        return None

    # Reject isolated words such as "Pharma".
    words = tail.split()

    if len(words) < 2 and not LEGAL_COMPANY_WORDS.search(tail):
        return None

    return tail


def _company(lines, regex):
    candidates = []

    for match, confidence in search_windows(lines, regex):
        name = _clean_company(match.group("tail"))

        if name:
            candidates.append((name, confidence))

    if not candidates:
        return None

    name, confidence = max(
        candidates,
        key=lambda item: (
            bool(LEGAL_COMPANY_WORDS.search(item[0])),
            len(item[0]),
        ),
    )

    return Candidate(name, confidence)


def extract_manufacturer(lines):
    candidates = []

    # First, collect candidates directly associated with the label.
    for index, line in enumerate(lines):
        if not re.search(
            r"\b(?:MANUFACTURED\s+BY|MANUFACTURED\s+AT|"
            r"MFD\.?\s*BY|MFG\.?\s*BY)\b",
            line.text,
            re.IGNORECASE,
        ):
            continue

        # The company name may be several OCR lines after the label.
        for following in lines[index:index + 9]:
            name = _clean_company(following.text)

            if name:
                candidates.append((name, following.confidence))

    # Also use the existing regex-based extraction.
    fallback = _company(lines, p.MFR_RE)

    if fallback:
        candidates.append((fallback.value, fallback.confidence))

    # Avoid selecting the marketer as the manufacturer.
    marketer = extract_marketed_by(lines)
    marketer_name = (
        _clean_text(str(marketer.value)).lower()
        if marketer
        else None
    )

    candidates = [
        item for item in candidates
        if _clean_text(item[0]).lower() != marketer_name
    ]

    if not candidates:
        return None

    name, confidence = max(
        candidates,
        key=lambda item: (
            bool(LEGAL_COMPANY_WORDS.search(item[0])),
            len(item[0]),
        ),
    )

    return Candidate(name, confidence)


def extract_marketed_by(lines):
    return _company(lines, p.MKT_RE)


def extract_license(lines):
    best = None

    for match, confidence in search_windows(lines, p.LIC_RE):
        value = _clean_text(match.group("val"))

        if re.search(r"\d", value):
            best = _better(best, Candidate(value, confidence))

    return best


def extract_all(lines) -> dict[str, Candidate | None]:
    return {
        "brand_name": extract_brand(lines),
        "generic_name": extract_generic(lines),
        "strength": extract_strength(lines),
        "manufacturer": extract_manufacturer(lines),
        "marketed_by": extract_marketed_by(lines),
        "batch_number": extract_batch(lines),
        "manufacturing_date": extract_mfg_date(lines),
        "expiry_date": extract_expiry(lines),
        "mrp": extract_mrp(lines),
        "dosage_form": extract_dosage_form(lines),
        "manufacturing_license": extract_license(lines),
    }
