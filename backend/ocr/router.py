
import uuid

from fastapi import APIRouter, Depends, File, Response, UploadFile
from fastapi.responses import JSONResponse

from backend.ocr.config import get_settings
from backend.ocr.exceptions import FileTooLargeError, OCRError
from backend.ocr.mock import load_mock
from backend.ocr.schemas import ErrorDetail, ErrorResponse, ScanResult

router = APIRouter(prefix="/api/v1/ocr", tags=["ocr"])


# TEMP STUB - delete when the shared auth is merged (Step 16)
def get_current_user_stub():
    return {"id": 1, "role": "user"}


def new_request_id() -> str:
    return f"scan_{uuid.uuid4().hex[:12]}"


async def _read_limited(upload: UploadFile, limit: int) -> bytes:
    data = await upload.read(limit + 1)

    if len(data) > limit:
        raise FileTooLargeError(
            f"File is larger than {limit // (1024 * 1024)} MB."
        )

    return data


@router.get("/health")
def health():
    return {"status": "ok", "mock": get_settings().use_mock}


@router.post("/scan", response_model=ScanResult)
async def scan(
    response: Response,
    front_image: UploadFile = File(...),# noqa: B008
    back_image: UploadFile | None = File(None),# noqa: B008
    mock_case: str = "success",
    user=Depends(get_current_user_stub),# noqa: B008
):
    settings = get_settings()
    request_id = new_request_id()
    headers = {"X-Request-ID": request_id}

    try:
        await _read_limited(front_image, settings.max_upload_bytes)

        if back_image is not None and back_image.filename:
            await _read_limited(back_image, settings.max_upload_bytes)

        result = load_mock(mock_case, request_id)

        response.headers["X-Request-ID"] = request_id
        return result

    except OCRError as e:
        body = ErrorResponse(
            request_id=request_id,
            error=ErrorDetail(code=e.code, message=e.message)
        )

        return JSONResponse(
            status_code=e.http_status,
            headers=headers,
            content=body.model_dump()
        )
