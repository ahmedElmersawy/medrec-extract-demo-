"""Optional translation of the patient's OWN typed words (reason, symptoms, questions, allergies, conditions).

This is the only AI step in the brief (spec rule B6). Off by default. It never sees results or medicines.
Failure is never fatal: the brief then shows the original text only, marked "translation not available".
"""

from __future__ import annotations

import httpx

from brief.config import Settings
from brief.labels import is_arabic

NAMES = {"en": "English", "ar": "Arabic"}
PROMPT = ("Translate the patient's text below into {target}. It was written by a patient for their doctor. "
          "Translate faithfully: keep every medicine name, number and unit exactly as written; add nothing, "
          "explain nothing, correct nothing. Reply with the translation only.\n\n{text}")


def mock(text: str, target: str) -> str:
    """Deterministic stand-in for tests and the demo."""
    return f"[{NAMES[target]} translation of the patient's text]"


def gemini(settings: Settings):
    key = settings.gemini_api_key.get_secret_value() if settings.gemini_api_key else ""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.translate_model}:generateContent"

    def run(text: str, target: str) -> str | None:
        if not key:
            return None
        body = {"contents": [{"role": "user", "parts": [{"text": PROMPT.format(target=NAMES[target], text=text)}]}],
                "generationConfig": {"temperature": 0, "maxOutputTokens": 1024}}
        try:
            r = httpx.post(url, json=body, headers={"x-goog-api-key": key},
                           timeout=settings.translate_timeout_seconds)
            r.raise_for_status()
            parts = r.json()["candidates"][0]["content"]["parts"]
            out = "".join(p.get("text", "") for p in parts).strip()
        except Exception:  # noqa: BLE001 - any failure: show the original only
            return None
        if not out or (target == "ar") != is_arabic(out):
            return None  # wrong language back: do not show it
        return out

    return run


def translator(settings: Settings, wanted: bool):
    if not wanted or settings.translate_provider == "off":
        return None
    if settings.translate_provider == "mock":
        return mock
    if not settings.translate_paid_key:
        return None  # fail closed: no confirmed paid key, no translation
    return gemini(settings)
