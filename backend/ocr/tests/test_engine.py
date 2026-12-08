import numpy as np

from backend.ocr.config import get_settings
from backend.ocr.engines.mock_engine import MockEngine
from backend.ocr.engines.runner import ocr_best_variant


def test_ocr_best_variant_with_mock():
    rgb = np.ones((300, 1200, 3), dtype=np.uint8) * 255
    engine = MockEngine(["BATCH NO. AB1234"])

    lines, variant = ocr_best_variant(rgb, engine, get_settings())

    assert "AB1234" in lines[0].text
    assert variant != ""