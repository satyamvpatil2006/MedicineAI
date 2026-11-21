import cv2
import numpy as np


def make_variants(rgb: np.ndarray, names: list[str]) -> dict[str, np.ndarray]:
    """Create cleaned-up image versions for OCR."""
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    out: dict[str, np.ndarray] = {}
    clahe = None

    for name in names:
        if name == "gray":
            out[name] = gray

        elif name in ("clahe", "threshold"):
            clahe = (
                clahe
                if clahe is not None
                else cv2.createCLAHE(2.0, (8, 8)).apply(gray)
            )

            out[name] = (
                clahe
                if name == "clahe"
                else cv2.adaptiveThreshold(
                    clahe,
                    255,
                    cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                    cv2.THRESH_BINARY,
                    31,
                    15,
                )
            )

        elif name == "inverted":
            out[name] = cv2.bitwise_not(gray)

        elif name == "upscaled":
            out[name] = cv2.resize(
                gray,
                None,
                fx=2,
                fy=2,
                interpolation=cv2.INTER_CUBIC,
            )

    return out