
import logging
import time
import uuid
from dataclasses import dataclass

from backend.ocr import warning_codes as wc
from backend.ocr.codes.decoder import decode_codes, split_codes
from backend.ocr.config import get_settings
from backend.ocr.engines import get_engine
from backend.ocr.engines.base import OCREngine
from backend.ocr.engines.runner import ocr_best_variant
from backend.ocr.extraction.fields import extract_all
from backend.ocr.extraction.merge import merge_all
from backend.ocr.preprocessing.normalize import normalize
from backend.ocr.preprocessing.quality import assess_quality
from backend.ocr.schemas import (
    ExtractedFields,
    ImageInfo,
    ImageSide,
    MoneyField,
    ScanResult,
    TextField,
)
from backend.ocr.validation import validate_image

logger = logging.getLogger("backend.ocr")


@dataclass
class ImageInput:
    data: bytes
    filename: str


def new_request_id() -> str:
    return f"scan_{uuid.uuid4().hex[:12]}"


def _to_fields(merged) -> ExtractedFields:
    data = {}

    for name, c in merged.items():
        if c is None:
            continue

        conf = round(c.confidence, 2)

        data[name] = (
            MoneyField(value=c.value, confidence=conf)
            if name == "mrp"
            else TextField(value=str(c.value), confidence=conf)
        )

    return ExtractedFields(**data)


def _temp_status(fields: ExtractedFields, has_codes: bool) -> str:
    """TEMP for the MVP. Replaced by the real rules in Step 13."""
    critical = (
        fields.brand_name,
        fields.batch_number,
        fields.expiry_date,
    )

    if all(f.value for f in critical):
        return "success"

    if any(
        getattr(fields, n).value
        for n in ExtractedFields.model_fields
    ) or has_codes:
        return "partial"

    return "failed"


def process_scan(
    front: ImageInput,
    back: ImageInput | None = None,
    request_id: str | None = None,
    engine: OCREngine | None = None,
) -> ScanResult:
    """The ONE function Member 1's /verify calls. Works fully in memory. Saves nothing."""
    started = time.perf_counter()
    s = get_settings()
    request_id = request_id or new_request_id()
    engine = engine or get_engine()

    warnings, texts, code_items, per_side = [], [], [], []

    sides = {"front": front}

    if back is not None:
        sides["back"] = back
    else:
        warnings.append(
            wc.warn(wc.BACK_IMAGE_MISSING, "No back image was provided.")
        )

    names = {}

    for side, item in sides.items():
        v = validate_image(item.data, item.filename, s)
        names[side] = v.filename

        rgb = normalize(v.image, s.work_long_side)

        warnings += assess_quality(
            rgb, (v.width, v.height), side, s
        ).warnings

        code_items += decode_codes(rgb, side)

        lines, _variant = ocr_best_variant(rgb, engine, s)

        if not lines:
            warnings.append(
                wc.warn(
                    wc.NO_TEXT_DETECTED,
                    f"No text found on the {side} image.",
                )
            )

        texts.append("\n".join(l.text for l in lines))
        per_side.append(extract_all(lines))

    merged, merge_warnings = merge_all(per_side)
    warnings += merge_warnings

    for name, cand in merged.items():
        if cand is None:
            warnings.append(
                wc.warn(wc.FIELD_NOT_FOUND, f"Could not find {name}.", name)
            )

    fields = _to_fields(merged)
    codes = split_codes(code_items)

    result = ScanResult(
        request_id=request_id,
        status=_temp_status(fields, bool(code_items)),
        image_info=ImageInfo(
            front=ImageSide(image_filename=names["front"]),
            back=(
                ImageSide(image_filename=names["back"])
                if "back" in names
                else None
            ),
        ),
        extracted_fields=fields,
        codes=codes,
        raw_ocr_text="\n\n".join(texts),
        warnings=warnings,
    )

    # Log only safe facts. Never log OCR text or images.
    logger.info(
        "scan %s status=%s warnings=%d time=%.2fs",
        request_id,
        result.status,
        len(warnings),
        time.perf_counter() - started,
    )

    return result
