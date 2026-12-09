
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
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)

    # Divide the image into regions to reduce background influence.
    h, w = gray.shape
    tiles = []

    for y in range(0, h, max(1, h // 4)):
        for x in range(0, w, max(1, w // 4)):
            tile = gray[y:min(y + h // 4, h), x:min(x + w // 4, w)]
            if tile.size:
                tiles.append(tile)

    # Measure sharpness in regions containing visible edges.
    sharpness = []
    for tile in tiles:
        if tile.std() > 10:
            sharpness.append(
                float(cv2.Laplacian(tile, cv2.CV_64F).var())
            )

    blur = (
        float(np.median(sharpness))
        if sharpness
        else float(cv2.Laplacian(gray, cv2.CV_64F).var())
    )

    # Use regional brightness instead of only the whole-image average.
    brightness = float(np.median([tile.mean() for tile in tiles]))

    # Detect localized near-white regions, not uniformly white packaging.
    glare_mask = gray >= 250
    glare = float(glare_mask.mean())
    localized_glare = 0.05 < glare < 0.35 and gray.std() > 15

    label = side.capitalize()
    warnings = []
    factor = 1.0

    if blur < s.blur_threshold:
        warnings.append(
            wc.warn(
                wc.IMAGE_BLURRY,
                f"{label} image may be blurry; results may be unreliable.",
            )
        )
        factor *= 0.85

    if brightness < s.dark_threshold:
        warnings.append(
            wc.warn(
                wc.IMAGE_TOO_DARK,
                f"{label} image is too dark.",
            )
        )
        factor *= 0.9

    if localized_glare:
        warnings.append(
            wc.warn(
                wc.IMAGE_GLARE,
                f"{label} image may have strong glare or reflections.",
            )
        )
        factor *= 0.9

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
        brightness=brightness,
        glare_ratio=glare,
        factor=max(factor, 0.6),
        warnings=warnings,
    )
