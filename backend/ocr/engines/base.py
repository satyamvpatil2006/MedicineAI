from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np


@dataclass
class OCRLine:
    text: str
    confidence: float
    bbox: tuple[int, int, int, int] | None = None


class OCREngine(ABC):
    name: str

    @abstractmethod
    def read(self, image: np.ndarray) -> list[OCRLine]:
        ...