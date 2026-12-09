
from backend.ocr import warning_codes as wc
from backend.ocr.extraction.fields import Candidate
from backend.ocr.schemas import ScanWarning


def _same(a, b) -> bool:
    return str(a).strip().casefold() == str(b).strip().casefold()


def merge_field(
    name: str,
    cands: list[Candidate | None],
) -> tuple[Candidate | None, list[ScanWarning]]:
    available = [c for c in cands if c is not None]

    if not available:
        return None, []

    # Brand names should prefer the front image.
    if name == "brand_name" and cands[0] is not None:
        best = cands[0]
    else:
        best = max(available, key=lambda c: c.confidence)

    if len(available) == 1:
        return best, []

    if all(_same(c.value, best.value) for c in available):
        return Candidate(
            best.value,
            min(1.0, best.confidence + 0.03),
        ), []

    msg = (
        f"Front and back gave different values for {name}; "
        "selected the preferred candidate."
    )

    return best, [
        wc.warn(wc.MULTIPLE_CANDIDATES, msg, name)
    ]


def merge_all(per_side: list[dict[str, Candidate | None]]):
    merged, warnings = {}, []

    if not per_side:
        return merged, warnings

    for name in per_side[0]:
        merged[name], field_warnings = merge_field(
            name,
            [side[name] for side in per_side],
        )
        warnings.extend(field_warnings)

    return merged, warnings
