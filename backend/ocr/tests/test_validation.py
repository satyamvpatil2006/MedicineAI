
import io

import pytest
from PIL import Image

from backend.ocr.config import OCRSettings
from backend.ocr.exceptions import (
    FileTooLargeError,
    InvalidImageError,
    UnsupportedFileTypeError,
)
from backend.ocr.validation import safe_filename, validate_image


@pytest.fixture
def settings():
    return OCRSettings()


def make_image(size=(800, 600)):
    buffer = io.BytesIO()
    Image.new("RGB", size, "white").save(buffer, format="JPEG")
    return buffer.getvalue()


def test_valid_jpeg(settings):
    result = validate_image(make_image(), "medicine.jpg", settings)

    assert result.width == 800
    assert result.height == 600
    assert result.filename == "medicine.jpg"


def test_empty_file(settings):
    with pytest.raises(InvalidImageError):
        validate_image(b"", "empty.jpg", settings)


def test_text_file_disguised_as_jpg(settings):
    with pytest.raises(UnsupportedFileTypeError):
        validate_image(b"This is not an image", "fake.jpg", settings)


def test_oversized_file(settings):
    data = b"\xff\xd8\xff" + b"x" * settings.max_upload_bytes

    with pytest.raises(FileTooLargeError):
        validate_image(data, "large.jpg", settings)


def test_corrupted_jpeg(settings):
    data = b"\xff\xd8\xff" + b"corrupted data"

    with pytest.raises(InvalidImageError):
        validate_image(data, "broken.jpg", settings)


def test_image_too_small(settings):
    with pytest.raises(InvalidImageError):
        validate_image(make_image((100, 100)), "small.jpg", settings)


def test_safe_filename():
    assert safe_filename("../../my medicine.jpg") == "my_medicine.jpg"


def test_safe_filename_with_special_characters():
    assert safe_filename("med@cine#123.jpg") == "med_cine_123.jpg"

def test_truncated_jpeg(settings):
    data = make_image()
    truncated = data[:len(data) // 2]

    with pytest.raises(InvalidImageError):
        validate_image(truncated, "truncated.jpg", settings)


def test_safe_filename_path():
    assert safe_filename("../../etc/passwd") == "passwd"


def test_safe_filename_spaces_and_parentheses():
    assert safe_filename("my medicine (1).jpg") == "my_medicine__1_.jpg"