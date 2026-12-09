"""Vision API: Gemini description of uploaded pack photos."""
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool

from backend.auth.models import User
from backend.auth.security import get_current_user
from backend.ocr.config import get_settings
from backend.ocr.exceptions import OCRError
from backend.ocr.router import _read_limited
from backend.ocr.validation import validate_image
from backend.vision.gemini_vision import VisionUnavailable, analyze_images

router = APIRouter(prefix="/api/v1/vision", tags=["vision"])


@router.post("/analyze")
async def analyze(
    front_image: UploadFile = File(...),  # noqa: B008
    back_image: UploadFile | None = File(None),  # noqa: B008
    user: User = Depends(get_current_user),
):
    s = get_settings()
    try:
        images = [await _read_limited(front_image, s.max_upload_bytes)]
        if back_image is not None and back_image.filename:
            images.append(await _read_limited(back_image, s.max_upload_bytes))
        for data in images:
            validate_image(data, "upload", s)
    except OCRError as e:
        raise HTTPException(status_code=e.http_status, detail=e.message) from e

    try:
        return await run_in_threadpool(analyze_images, images)
    except VisionUnavailable as e:
        raise HTTPException(status_code=503, detail=f"NOT YET DONE: {e}") from e
