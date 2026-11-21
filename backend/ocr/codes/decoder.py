import cv2
import numpy as np
import zxingcpp

from backend.ocr.schemas import CodeItem, Codes


def decode_codes(rgb: np.ndarray, side: str) -> list[CodeItem]:
    """Try original, grayscale and contrast-enhanced images."""
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    clahe = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8),
    ).apply(gray)

    seen, items = set(), []

    for img in (rgb, gray, clahe):
        for r in zxingcpp.read_barcodes(img):
            fmt = str(r.format).split(".")[-1]

            if not r.text or (r.text, fmt) in seen:
                continue

            seen.add((r.text, fmt))
            items.append(CodeItem(data=r.text, format=fmt, side=side))

    return items


def split_codes(items: list[CodeItem]) -> Codes:
    qr = [i for i in items if "QR" in i.format.upper()]
    bars = [i for i in items if "QR" not in i.format.upper()]

    return Codes(qr_codes=qr, barcodes=bars)