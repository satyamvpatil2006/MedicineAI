import io

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image

from backend.ocr.config import get_settings
from backend.ocr.router import router


def jpeg_bytes(size=(800, 600)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, "white").save(buf, "JPEG")
    return buf.getvalue()


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("OCR_USE_MOCK", "true")
    get_settings.cache_clear()
    app = FastAPI()
    app.include_router(router)
    yield TestClient(app)
    get_settings.cache_clear()


def test_mock_scan_front_only(client):
    r = client.post(
        "/api/v1/ocr/scan",
        files={"front_image": ("f.jpg", jpeg_bytes(), "image/jpeg")},
    )
    assert r.status_code == 200
    assert r.json()["status"] == "success"
    assert r.headers["X-Request-ID"].startswith("scan_")


def test_mock_partial_case(client):
    r = client.post(
        "/api/v1/ocr/scan?mock_case=partial",
        files={
            "front_image": ("f.jpg", jpeg_bytes(), "image/jpeg"),
            "back_image": ("b.jpg", jpeg_bytes(), "image/jpeg"),
        },
    )
    assert r.json()["status"] == "partial"


def test_missing_front_image_is_422(client):
    assert client.post("/api/v1/ocr/scan").status_code == 422