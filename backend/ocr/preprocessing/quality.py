
from dataclasses import dataclass, field

import cv2
import numpy as np

from backend.ocr import warning_codes as wc
from backend.ocr.config import OCRSettings
from backend.ocr.schemas import ScanWarning


@dataclass
class QualityReport:
    blur_score: float
    brightness: float
    glare_ratio: float
    factor: float
    warnings: list[ScanWarning] = field(default_factory=list)


def assess_quality(
    rgb: np.ndarray,
    original_size: tuple[int, int],
    side: str,
    s: OCRSettings,
) -> QualityReport:
    # Convert RGB image to grayscale
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)

    # Measure image sharpness (lower means more blurry)
    blur = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    # Calculate average brightness
    bright = float(gray.mean())

    # Calculate proportion of almost-white pixels
    glare = float((gray >= 250).mean())

    label = side.capitalize()
    warnings = []
    factor = 1.0

    # Check for blur
    if blur < s.blur_threshold:
        warnings.append(
            wc.warn(
                wc.IMAGE_BLURRY,
                f"{label} image looks blurry; results may be unreliable.",
            )
        )
        factor *= 0.85

    # Check for darkness
    if bright < s.dark_threshold:
        warnings.append(
            wc.warn(
                wc.IMAGE_TOO_DARK,
                f"{label} image is too dark.",
            )
        )
        factor *= 0.9

    # Check for glare
    if glare > s.glare_ratio:
        warnings.append(
            wc.warn(
                wc.IMAGE_GLARE,
                f"{label} image has strong glare or reflections.",
            )
        )
        factor *= 0.9

    # Check for low resolution
    if max(original_size) < s.warn_low_res_long_side:
        warnings.append(
            wc.warn(
                wc.IMAGE_LOW_RESOLUTION,
                f"{label} image has low resolution.",
            )
        )
        factor *= 0.85

    return QualityReport(
        blur_score=blur,
        brightness=bright,
        glare_ratio=glare,
        factor=max(factor, 0.6),
        warnings=warnings,
    )
