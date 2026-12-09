
import io

import numpy as np
from PIL import Image

from backend.ocr.config import OCRSettings
from backend.ocr.preprocessing.normalize import normalize
from backend.ocr.preprocessing.quality import assess_quality


def test_flat_grey_image_detects_blur():
    img = Image.new("RGB", (900, 700), (128, 128, 128))
    report = assess_quality(
        np.array(img), img.size, "front", OCRSettings()
    )

    assert any(w.code == "IMAGE_BLURRY" for w in report.warnings)


def test_dark_image_detects_darkness():
    img = Image.new("RGB", (900, 700), (10, 10, 10))
    report = assess_quality(
        np.array(img), img.size, "front", OCRSettings()
    )

    assert any(w.code == "IMAGE_TOO_DARK" for w in report.warnings)


def test_uniform_white_image_does_not_detect_glare():
    img = Image.new("RGB", (900, 700), "white")
    report = assess_quality(
        np.array(img), img.size, "front", OCRSettings()
    )

    assert not any(w.code == "IMAGE_GLARE" for w in report.warnings)


def test_low_resolution_warning():
    img = Image.new("RGB", (600, 400), (128, 128, 128))
    report = assess_quality(
        np.array(img), img.size, "front", OCRSettings()
    )

    assert any(
        w.code == "IMAGE_LOW_RESOLUTION"
        for w in report.warnings
    )


def test_exif_rotation():
    img = Image.new("RGB", (800, 400), "white")

    exif = img.getexif()
    exif[274] = 6

    buffer = io.BytesIO()
    img.save(buffer, "JPEG", exif=exif)
    buffer.seek(0)

    rotated_img = Image.open(buffer)
    result = normalize(rotated_img, 2000)

    assert result.shape[0] == 800
    assert result.shape[1] == 400


def test_large_image_is_resized():
    img = Image.new("RGB", (4000, 3000), "white")
    result = normalize(img, 2000)

    assert result.shape[1] == 2000
    assert result.shape[0] == 1500
            