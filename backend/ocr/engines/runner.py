import numpy as np

from backend.ocr.config import OCRSettings
from backend.ocr.engines.base import OCREngine, OCRLine
from backend.ocr.preprocessing.enhance import make_variants


def ocr_best_variant(
    rgb: np.ndarray, engine: OCREngine, s: OCRSettings
) -> tuple[list[OCRLine], str]:
    best, best_name, best_score = [], "", -1.0

    for name, img in make_variants(rgb, s.variant_list).items():
        lines = engine.read(img)
        score = sum(len(line.text) * line.confidence for line in lines)

        if score > best_score:
            best, best_name, best_score = lines, name, score

    return best, best_name