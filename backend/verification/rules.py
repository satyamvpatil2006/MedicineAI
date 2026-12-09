"""Rule checks on label data. Each rule returns an evidence item:
{id, label, outcome: ok | warning | concern | not_checked, detail}."""
import re
from datetime import date


def _val(fields: dict, name: str):
    return (fields.get(name) or {}).get("value")


def _conf(fields: dict, name: str) -> float:
    return float((fields.get(name) or {}).get("confidence") or 0.0)


def _month(value):
    m = re.match(r"^(\d{4})-(\d{2})$", str(value or ""))
    if not m:
        return None
    year, month = int(m.group(1)), int(m.group(2))
    return (year, month) if 1 <= month <= 12 else None


def _item(rule_id, label, outcome, detail):
    return {"id": rule_id, "label": label, "outcome": outcome, "detail": detail}


def check_expiry(fields, today=None):
    today = today or date.today()
    exp = _month(_val(fields, "expiry_date"))
    if exp is None:
        return _item("expiry", "Expiry date", "concern", "No readable expiry date on the label.")
    months_left = (exp[0] - today.year) * 12 + (exp[1] - today.month)
    if months_left < 0:
        return _item("expiry", "Expiry date", "concern", "The medicine appears to be expired.")
    if months_left < 3:
        return _item("expiry", "Expiry date", "warning", f"Expires in about {months_left} month(s).")
    return _item("expiry", "Expiry date", "ok", "Expiry date is in the future.")


def check_date_order(fields):
    mfg, exp = _month(_val(fields, "manufacturing_date")), _month(_val(fields, "expiry_date"))
    if mfg is None or exp is None:
        return _item("date_order", "Manufacturing vs expiry", "not_checked", "Both dates are needed.")
    if mfg >= exp:
        return _item("date_order", "Manufacturing vs expiry", "concern", "Manufacturing date is not before the expiry date.")
    return _item("date_order", "Manufacturing vs expiry", "ok", "Dates are in a sensible order.")


def check_batch(fields):
    if _val(fields, "batch_number"):
        return _item("batch", "Batch number", "ok", "A batch number is printed.")
    return _item("batch", "Batch number", "concern", "No batch number could be read.")


def check_license(fields):
    if _val(fields, "manufacturing_license"):
        return _item("license", "Manufacturing licence", "ok", "A licence number is printed.")
    return _item("license", "Manufacturing licence", "warning", "No manufacturing licence number could be read.")


def check_codes(codes):
    total = len(codes.get("qr_codes", [])) + len(codes.get("barcodes", []))
    if total:
        return _item("codes", "QR / barcode", "ok", f"{total} code(s) decoded (content is not validated against a manufacturer).")
    return _item("codes", "QR / barcode", "warning", "No QR code or barcode could be decoded.")


def check_ocr_confidence(fields):
    confs = [_conf(fields, n) for n in fields if _val(fields, n)]
    if not confs:
        return _item("ocr_conf", "Text reading quality", "concern", "Nothing could be read from the label.")
    avg = sum(confs) / len(confs)
    if avg < 0.6:
        return _item("ocr_conf", "Text reading quality", "warning", f"Low reading confidence ({avg:.0%}); retake the photo.")
    return _item("ocr_conf", "Text reading quality", "ok", f"Average reading confidence {avg:.0%}.")


def check_vision(vision):
    if not vision:
        return _item("vision", "Visual inspection", "not_checked", "No visual analysis available.")
    anomalies = [str(a) for a in vision.get("anomalies") or []]
    if anomalies:
        return _item("vision", "Visual inspection", "warning", "Visible anomalies: " + "; ".join(anomalies[:5]))
    if vision.get("print_quality") == "poor" or vision.get("text_legible") is False:
        return _item("vision", "Visual inspection", "warning", "Print quality looks poor or text is hard to read.")
    return _item("vision", "Visual inspection", "ok", "No visual anomalies reported.")


def run_rules(fields: dict, codes: dict, vision: dict | None = None) -> list[dict]:
    return [
        check_expiry(fields),
        check_date_order(fields),
        check_batch(fields),
        check_license(fields),
        check_codes(codes),
        check_ocr_confidence(fields),
        check_vision(vision),
    ]
