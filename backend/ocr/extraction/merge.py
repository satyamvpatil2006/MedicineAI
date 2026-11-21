from backend.ocr import warning_codes as wc
from backend.ocr.extraction.fields import Candidate
from backend.ocr.schemas import ScanWarning


def _same(a, b) -> bool:
    return str(a).strip().casefold() == str(b).strip().casefold()


def merge_field(
    name: str,
    cands: list[Candidate | None],
) -> tuple[Candidate | None, list[ScanWarning]]:
    cands = [c for c in cands if c is not None]

    if not cands:
        return None, []

    best = max(cands, key=lambda c: c.confidence)

    if len(cands) == 1:
        return best, []

    if all(_same(c.value, best.value) for c in cands):
        return Candidate(best.value, min(1.0, best.confidence + 0.03)), []

    msg = f"Front and back gave different values for {name}; kept the more confident one."
    return best, [wc.warn(wc.MULTIPLE_CANDIDATES, msg, name)]


def merge_all(per_side: list[dict[str, Candidate | None]]):
    merged, warnings = {}, []

    for name in per_side[0]:
        merged[name], w = merge_field(
            name,
            [side[name] for side in per_side],
        )
        warnings += w

    return merged, warnings