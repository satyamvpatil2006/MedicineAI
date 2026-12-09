
import numpy as np

from backend.ocr.config import OCRSettings
from backend.ocr.engines.base import OCREngine, OCRLine
from backend.ocr.preprocessing.enhance import make_variants


def ocr_best_variant(
    rgb: np.ndarray,
    engine: OCREngine,
    s: OCRSettings,
) -> tuple[list[OCRLine], str]:
    """Select the best complete OCR result while preserving line order."""

    best: list[OCRLine] = []
    best_name = ""
    best_score = -1.0

    for name, img in make_variants(rgb, s.variant_list).items():
        lines = engine.read(img)

        score = sum(
            len(line.text.strip()) * line.confidence
            for line in lines
            if line.text.strip()
        )

        if score > best_score:
            best_score = score
            best = lines
            best_name = name

    return best, best_name
