"""End-to-end pipeline: image -> OCR/codes -> RAG identification.

Stages that have no implementation in the project yet (vision,
verification, counterfeit model, report) are reported as NOT YET DONE.
"""
import importlib
import inspect

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.api.medicine import get_rag, index_is_built
from backend.auth.models import User
from backend.auth.security import get_current_user
from backend.inventory.database import get_db
from backend.ocr.config import get_settings
from backend.ocr.exceptions import OCRError
from backend.ocr.mock import load_mock
from backend.ocr.router import _read_limited
from backend.ocr.schemas import ErrorDetail, ErrorResponse, ScanResult
from backend.ocr.service import ImageInput, new_request_id, process_scan
from backend.ocr.validation import safe_filename, validate_image
from backend.llm.report_generator import generate_report
from backend.verification.service import verify
from backend.vision import gemini_vision

router = APIRouter(prefix="/api/v1/pipeline", tags=["pipeline"])

NOT_YET_DONE = "NOT YET DONE"


def _module_is_empty(*names: str) -> bool:
    """True when none of the modules defines any public function/class."""
    for name in names:
        try:
            module = importlib.import_module(name)
        except Exception:
            continue
        for key, value in vars(module).items():
            if key.startswith("_"):
                continue
            if (
                inspect.isfunction(value) or inspect.isclass(value)
            ) and getattr(value, "__module__", None) == name:
                return False
    return True


def _stage(stage_id, label, state, detail=""):
    return {"id": stage_id, "label": label, "state": state, "detail": detail}


def _not_done(stage_id, label, *modules):
    return _stage(
        stage_id,
        label,
        "not_yet_done",
        NOT_YET_DONE
        if (not modules or _module_is_empty(*modules))
        else "Implemented but not connected",
    )


@router.get("/status")
def status(db: Session = Depends(get_db)):
    stages = []

    # OCR
    try:
        import pytesseract

        version = str(pytesseract.get_tesseract_version())
        stages.append(_stage("ocr", "Label OCR + QR/barcode", "ready", f"Tesseract {version}"))
    except Exception:
        if get_settings().use_mock:
            stages.append(_stage("ocr", "Label OCR + QR/barcode", "ready", "Mock mode"))
        else:
            stages.append(
                _stage("ocr", "Label OCR + QR/barcode", "unavailable", "Tesseract is not installed")
            )

    # RAG
    if index_is_built():
        stages.append(_stage("rag", "Medicine identification (RAG)", "ready", "Index built"))
    else:
        stages.append(
            _stage("rag", "Medicine identification (RAG)", "not_yet_done", f"{NOT_YET_DONE}: dataset/index not built")
        )

    # Database
    try:
        db.execute(text("SELECT 1"))
        stages.append(_stage("database", "Accounts + pharmacy inventory (DB)", "ready"))
    except Exception:
        stages.append(_stage("database", "Accounts + pharmacy inventory (DB)", "unavailable", "Database unreachable"))

    if gemini_vision.is_configured():
        stages.append(_stage("vision", "Vision analysis (Gemini)", "ready", "GEMINI_API_KEY set"))
    else:
        stages.append(_stage("vision", "Vision analysis (Gemini)", "not_yet_done", f"{NOT_YET_DONE}: GEMINI_API_KEY not set"))
    stages.append(_stage("verification", "Verification engine (rules / comparator / scoring)", "ready"))
    stages.append(_not_done("counterfeit", "Counterfeit / anomaly model"))
    stages.append(_stage("report", "Final report generation", "ready", "Gemini" if gemini_vision.is_configured() else "Template (no GEMINI_API_KEY)"))

    return {"stages": stages}


def _identification_query(result: ScanResult):
    f = result.extracted_fields
    brand = f.brand_name.value
    generic = f.generic_name.value
    strength = f.strength.value
    maker = f.manufacturer.value
    form = f.dosage_form.value

    lines = []
    for label, value in (
        ("Brand", brand),
        ("Manufacturer", maker),
        ("Dosage form", form),
        ("Primary ingredient", generic),
        ("Primary strength", strength),
    ):
        if value:
            lines.append(f"{label}: {value}")

    ingredients = None
    if generic and strength and "+" not in strength:
        ingredients = f"{generic} {strength}"

    return "\n".join(lines), {
        "expected_brand": brand,
        "expected_ingredients": ingredients,
        "expected_manufacturer": maker,
        "expected_dosage_form": form,
    }


def _identify(result: ScanResult) -> dict:
    query, expected = _identification_query(result)
    if not query:
        return {
            "state": "skipped",
            "detail": "No medicine details were read from the label, so nothing to look up.",
            "candidates": [],
        }

    try:
        _, matcher = get_rag()
        matches = matcher.match_medicines(query, top_k=20, **expected)
    except FileNotFoundError:
        return {
            "state": "not_yet_done",
            "detail": f"{NOT_YET_DONE}: medicine dataset/index not built.",
            "candidates": [],
        }
    except Exception as exc:  # RAG dependencies missing, model unavailable...
        return {
            "state": "not_yet_done",
            "detail": f"{NOT_YET_DONE}: RAG engine unavailable ({exc}).",
            "candidates": [],
        }

    candidates = []
    for item in matches[:5]:
        item = dict(item)
        item.pop("search_text", None)
        candidates.append(item)

    return {"state": "done", "detail": "", "candidates": candidates, "query": query}


@router.post("/scan")
async def scan(
    front_image: UploadFile = File(...),  # noqa: B008
    back_image: UploadFile | None = File(None),  # noqa: B008
    mock_case: str = "success",
    user: User = Depends(get_current_user),
):
    settings = get_settings()
    request_id = new_request_id()

    try:
        front = ImageInput(
            data=await _read_limited(front_image, settings.max_upload_bytes),
            filename=safe_filename(front_image.filename),
        )
        back = None
        if back_image is not None and back_image.filename:
            back = ImageInput(
                data=await _read_limited(back_image, settings.max_upload_bytes),
                filename=safe_filename(back_image.filename),
            )

        if settings.use_mock:
            for item in (front, back):
                if item is not None:
                    validate_image(item.data, item.filename, settings)
            ocr_result = load_mock(mock_case, request_id)
        else:
            ocr_result = await run_in_threadpool(process_scan, front, back, request_id)

    except OCRError as e:
        body = ErrorResponse(
            request_id=request_id,
            error=ErrorDetail(code=e.code, message=e.message),
        )
        return JSONResponse(
            status_code=e.http_status,
            headers={"X-Request-ID": request_id},
            content=body.model_dump(),
        )

    identification = await run_in_threadpool(_identify, ocr_result)

    vision = {"state": "not_yet_done", "detail": f"{NOT_YET_DONE}: GEMINI_API_KEY not set"}
    vision_data = None
    if gemini_vision.is_configured():
        images = [front.data] + ([back.data] if back else [])
        try:
            vision_data = await run_in_threadpool(gemini_vision.analyze_images, images)
            vision = {"state": "done", "detail": "", "observations": vision_data}
        except gemini_vision.VisionUnavailable as exc:
            vision = {"state": "not_yet_done", "detail": f"{NOT_YET_DONE}: {exc}"}

    ocr_dict = ocr_result.model_dump()
    candidate = identification["candidates"][0] if identification["candidates"] else None
    verification_data = verify(ocr_dict, candidate, vision_data)
    report = await run_in_threadpool(
        generate_report, ocr_dict, candidate, verification_data, vision_data
    )

    return {
        "request_id": request_id,
        "ocr": ocr_dict,
        "identification": identification,
        "vision": vision,
        "verification": {"state": "done", "detail": "", **verification_data},
        "counterfeit": {"state": "not_yet_done", "detail": NOT_YET_DONE},
        "report": {"state": "done", "detail": "", **report},
    }
