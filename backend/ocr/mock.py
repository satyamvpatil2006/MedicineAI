
import json
from pathlib import Path

from backend.ocr.schemas import ScanResult

_DIR = Path(__file__).parent / "mock_data"


def load_mock(case: str, request_id: str) -> ScanResult:
    if case not in {"success", "partial", "failed"}:
        case = "success"

    data = json.loads(
        (_DIR / f"{case}.json").read_text(encoding="utf-8")
    )

    data["request_id"] = request_id

    return ScanResult.model_validate(data)
