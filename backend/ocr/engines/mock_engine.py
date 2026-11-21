import numpy as np

from backend.ocr.engines.base import OCREngine, OCRLine


class MockEngine(OCREngine):
    name = "mock"

    def __init__(self, texts: list[str], confidence: float = 0.95):
        self.texts, self.confidence = texts, confidence

    def read(self, image: np.ndarray) -> list[OCRLine]:
        return [
            OCRLine(t, self.confidence, (0, i * 40, 400, i * 40 + 30))
            for i, t in enumerate(self.texts)
        ]