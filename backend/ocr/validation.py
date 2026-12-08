
import io
import os
import re
from dataclasses import dataclass

from PIL import Image, UnidentifiedImageError

from backend.ocr.config import OCRSettings
from backend.ocr.exceptions import (
    FileTooLargeError,
    InvalidImageError,
    UnsupportedFileTypeError,
)


@dataclass
class ValidatedImage:
    filename: str
    image: Image.Image
    width: int
    height: int


def sniff_type(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def safe_filename(name: str | None) -> str:
    base = os.path.basename((name or "upload").replace("\\", "/"))
    base = re.sub(r"[^A-Za-z0-9._-]", "_", base)[:100]
    return base or "upload"


def validate_image(
    data: bytes,
    filename: str | None,
    s: OCRSettings,
) -> ValidatedImage:
    if not data:
        raise InvalidImageError("The file is empty.")

    if len(data) > s.max_upload_bytes:
        raise FileTooLargeError(
            f"File is larger than {s.max_upload_mb} MB."
        )

    if sniff_type(data) is None:
        raise UnsupportedFileTypeError(
            "Only JPEG, PNG and WebP images are allowed."
        )

    Image.MAX_IMAGE_PIXELS = s.max_image_pixels

    try:
        with Image.open(io.BytesIO(data)) as probe:
            if probe.width * probe.height > s.max_image_pixels:
                raise InvalidImageError("Image has too many pixels.")
            probe.verify()

        img = Image.open(io.BytesIO(data))
        img.load()

    except InvalidImageError:
        raise
    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError,
        SyntaxError,
    ) as e:
        raise InvalidImageError(
            "The image is corrupted or cannot be read."
        ) from e

    if min(img.size) < s.min_short_side:
        raise InvalidImageError(
            f"Image is too small (shortest side must be at least "
            f"{s.min_short_side} px)."
        )

    return ValidatedImage(
        safe_filename(filename),
        img,
        img.width,
        img.height,
    )
