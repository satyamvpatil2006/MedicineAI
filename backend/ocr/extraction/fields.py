import re
from dataclasses import dataclass

from backend.ocr.engines.base import OCRLine
from backend.ocr.extraction import patterns as p
from backend.ocr.extraction.dates import normalize_month_year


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