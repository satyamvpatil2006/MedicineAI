
import json

from backend.ocr.schemas import ScanResult

with open(
    "docs/contracts/ocr_scan_result.schema.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(ScanResult.model_json_schema(), f, indent=2)

print("OCR JSON Schema exported successfully!")
