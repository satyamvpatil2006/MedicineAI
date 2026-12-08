
from fastapi import APIRouter, Depends, File, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from backend.ocr.config import get_settings
from backend.ocr.exceptions import FileTooLargeError, OCRError
from backend.ocr.mock import load_mock
from backend.ocr.schemas import ErrorDetail, ErrorResponse, ScanResult
from backend.ocr.service import ImageInput, new_request_id, process_scan
from backend.ocr.validation import safe_filename, validate_image

router = APIRouter(prefix="/api/v1/ocr", tags=["ocr"])


# TEMP STUB - delete when the shared auth is merged (Step 16)
def get_current_user_stub():
    return {"id": 1, "role": "user"}


async def _read_limited(upload: UploadFile, limit: int) -> bytes:
    data = await upload.read(limit + 1)

    if len(data) > limit:
        raise FileTooLargeError(
            f"File is larger than {limit // (1024 * 1024)} MB."
        )

    return data


@router.get("/health")
def health():
    import pytesseract

    try:
        tess = str(pytesseract.get_tesseract_version())
    except pytesseract.TesseractNotFoundError:
        tess = None

    return {
        "status": "ok" if tess else "degraded",
        "mock": get_settings().use_mock,
        "tesseract": tess,
    }


@router.post("/scan", response_model=ScanResult)
async def scan(
    response: Response,
    front_image: UploadFile = File(...),  # noqa: B008
    back_image: UploadFile | None = File(None),  # noqa: B008
    mock_case: str = "success",
    user=Depends(get_current_user_stub),  # noqa: B008
):
    settings = get_settings()
    request_id = new_request_id()
    headers = {"X-Request-ID": request_id}

    try:
        front = ImageInput(
            data=await _read_limited(
                front_image, settings.max_upload_bytes
            ),
            filename=safe_filename(front_image.filename),
        )

        back = None
        if back_image is not None and back_image.filename:
            back = ImageInput(
                data=await _read_limited(
                    back_image, settings.max_upload_bytes
                ),
                filename=safe_filename(back_image.filename),
            )

        if settings.use_mock:
            for item in (front, back):
                if item is not None:
                    validate_image(item.data, item.filename, settings)

            result = load_mock(mock_case, request_id)

        else:
            result = await run_in_threadpool(
                process_scan, front, back, request_id
            )

        response.headers["X-Request-ID"] = request_id
        return result

    except OCRError as e:
        body = ErrorResponse(
            request_id=request_id,
            error=ErrorDetail(code=e.code, message=e.message),
        )

        return JSONResponse(
            status_code=e.http_status,
            headers=headers,
            content=body.model_dump(),
        )
