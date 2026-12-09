"""Gemini Vision: describes what is visible on a medicine pack.

Observations only. It does not decide whether a medicine is genuine.
"""
import base64
import json
import os

import httpx

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

PROMPT = (
    "You are inspecting photos of a medicine package (front, and back if given). "
    "Describe ONLY what is visible. Respond with JSON using exactly these keys: "
    '"packaging_condition" (string), "print_quality" ("good"|"fair"|"poor"), '
    '"text_legible" (boolean), "seal_or_tamper_evidence_visible" (boolean), '
    '"logo_or_hologram_visible" (boolean), "visible_brand" (string or null), '
    '"visible_strength" (string or null), "anomalies" (array of short strings: '
    "misspellings, blurred or uneven printing, mismatched fonts, damage, etc.). "
    "Do not state whether the medicine is genuine or fake."
)


class VisionUnavailable(Exception):
    pass


def is_configured() -> bool:
    return bool(os.getenv("GEMINI_API_KEY"))


def _mime(data: bytes) -> str:
    if data.startswith(b"\x89PNG"):
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return "image/jpeg"


def analyze_images(images: list[bytes], timeout: float = 60.0) -> dict:
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise VisionUnavailable("GEMINI_API_KEY is not set.")

    model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
    parts = [{"text": PROMPT}] + [
        {"inline_data": {"mime_type": _mime(i), "data": base64.b64encode(i).decode()}}
        for i in images
    ]

    try:
        response = httpx.post(
            GEMINI_URL.format(model=model),
            headers={"x-goog-api-key": key},
            json={
                "contents": [{"parts": parts}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
            },
            timeout=timeout,
        )
        response.raise_for_status()
        text = response.json()["candidates"][0]["content"]["parts"][0]["text"]
        data = json.loads(text)
    except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
        raise VisionUnavailable(f"Gemini request failed: {type(exc).__name__}") from exc

    if not isinstance(data, dict):
        raise VisionUnavailable("Gemini returned an unexpected response.")
    return data
