from functools import lru_cache

from backend.ocr.config import get_settings
from backend.ocr.engines.tesseract_engine import TesseractEngine


@lru_cache
def get_engine():
    s = get_settings()

    if s.engine == "tesseract":
        return TesseractEngine(s.psm_list, s.tesseract_cmd)

    raise ValueError(f"Unknown OCR engine: {s.engine}")