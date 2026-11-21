import numpy as np
import qrcode

from backend.ocr.codes.decoder import decode_codes, split_codes


def test_reads_qr_code():
    img = (
        qrcode.make("https://example.com/verify?id=123")
        .convert("RGB")
        .resize((400, 400))
    )

    items = decode_codes(np.array(img), "back")

    assert items
    assert items[0].data == "https://example.com/verify?id=123"
    assert split_codes(items).qr_codes[0].side == "back"


def test_no_code_gives_empty_list():
    img = np.full((400, 400, 3), 255, dtype=np.uint8)

    assert decode_codes(img, "front") == []


def test_damaged_qr_does_not_crash():
    img = (
        qrcode.make("test-damaged")
        .convert("RGB")
        .resize((400, 400))
    )

    arr = np.array(img)
    arr[150:250, 150:250] = 255

    decode_codes(arr, "front")