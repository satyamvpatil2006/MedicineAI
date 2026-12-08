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


def search_windows(lines: list[OCRLine], regex):
    """Search a line and the next line in case a field value wraps."""
    for i, line in enumerate(lines):
        nxt = lines[i + 1] if i + 1 < len(lines) else None
        text = line.text + (" " + nxt.text if nxt else "")

        for m in regex.finditer(text):
            conf = line.confidence
            if nxt and m.end() > len(line.text):
                conf = min(conf, nxt.confidence)
            yield m, conf


def _better(best: Candidate | None, new: Candidate) -> Candidate:
    return new if best is None or new.confidence > best.confidence else best


def extract_batch(lines):
    best = None

    for m, conf in search_windows(lines, p.BATCH_RE):
        val = m.group("val").strip()

        # A batch number must contain at least one digit.
        if re.search(r"\d", val):
            best = _better(best, Candidate(val, conf))

    return best


def _extract_date(lines, regex):
    best = None

    for m, conf in search_windows(lines, regex):
        for token in p.DATE_TOKEN_RE.finditer(m.group("tail")):
            value = normalize_month_year(token.group(0))

            if value:
                best = _better(best, Candidate(value, conf))
                break

    return best


def extract_expiry(lines):
    return _extract_date(lines, p.EXP_RE)


def extract_mfg_date(lines):
    return _extract_date(lines, p.MFG_RE)


def extract_brand(lines):
    """The tallest non-label text line is assumed to be the brand."""
    best = None

    for l in lines:
        text = l.text.strip()

        if len(text) < 3 or l.bbox is None or p.LABEL_RE.search(text):
            continue

        if sum(c.isalpha() for c in text) < len(text) * 0.5:
            continue

        height = l.bbox[3] - l.bbox[1]

        if best is None or height > best[0]:
            best = (height, l)

    if best is None:
        return None

    return Candidate(
        best[1].text.strip(),
        round(best[1].confidence * 0.9, 2),
    )

def extract_mrp(lines):
    for regex in (p.MRP_LABEL_RE, p.MRP_RS_RE):
        best = None
        for m, conf in search_windows(lines, regex):
            value = parse_money(m.group("num"))
            if value:
                best = _better(best, Candidate(value, conf))
        if best:
            return best
    return None


def extract_strength(lines):
    best = None
    for l in lines:
        for m in p.STRENGTH_RE.finditer(l.text):
            bonus = 1.0 if "+" in m.group(0) else 0.9
            best = _better(
                best,
                Candidate(m.group(0).strip(), l.confidence * bonus),
            )
    return best


def extract_dosage_form(lines):
    for l in lines:
        if m := p.FORM_RE.search(l.text):
            return Candidate(
                p.FORMS[m.group(1).lower()],
                round(l.confidence * 0.9, 2),
            )
    return None


def extract_generic(lines):
    best = None
    for m, conf in search_windows(lines, p.GENERIC_RE):
        best = _better(
            best,
            Candidate(m.group("val").strip(" ,.:-"), round(conf * 0.8, 2)),
        )
    return best


def _clean_company(tail: str) -> str | None:
    tail = tail.split(",")[0]
    if cut := p.CUT_RE.search(tail):
        tail = tail[:cut.start()]
    tail = tail.strip(" :-;|")
    return tail if len(tail) >= 3 else None


def _company(lines, regex):
    best = None
    for m, conf in search_windows(lines, regex):
        if name := _clean_company(m.group("tail")):
            best = _better(best, Candidate(name, conf))
    return best


def extract_manufacturer(lines):
    return _company(lines, p.MFR_RE)


def extract_marketed_by(lines):
    return _company(lines, p.MKT_RE)


def extract_license(lines):
    best = None
    for m, conf in search_windows(lines, p.LIC_RE):
        val = m.group("val").strip()
        if re.search(r"\d", val):
            best = _better(best, Candidate(val, conf))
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