"""Helpers for scribe tests. All audio and visits are made up."""

from __future__ import annotations

import io
import json
import wave

import httpx
from fastapi.testclient import TestClient
from scribe.config import Settings
from scribe.main import create_app
from scribe.providers import Http

KEY = "test-internal-key"
H = {"X-Internal-API-Key": KEY, "X-Patient-Consent": "store,ai,abroad"}  # tests use made-up visits


def wav(seconds: float = 1.0) -> bytes:
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b"\0\0" * int(16000 * seconds))
    return b.getvalue()


def settings(**kw) -> Settings:
    return Settings(_env_file=None, internal_api_key=KEY, **kw)


def client(handler=None, anthropic_client=None, **kw) -> TestClient:
    http = Http(transport=httpx.MockTransport(handler)) if handler else None
    return TestClient(create_app(settings(**kw), http=http, anthropic_client=anthropic_client))


def upload(c: TestClient, data: bytes | None = None, consent: str | None = "store,ai,abroad",
           **form) -> httpx.Response:
    fields = {"consent_confirmed": "true", **{k: str(v).lower() if isinstance(v, bool) else v
                                              for k, v in form.items()}}
    headers = {"X-Internal-API-Key": KEY} | ({"X-Patient-Consent": consent} if consent is not None else {})
    return c.post("/api/v1/ai/ingest-consultation-upload", headers=headers,
                  files={"file": ("visit.wav", wav() if data is None else data, "audio/wav")}, data=fields)


def visit(**over) -> dict:
    """A minimal model answer; override any field."""
    base = {"speakers": [{"label": "A", "role": "doctor"}, {"label": "B", "role": "patient"}],
            "visit_title": "Cough visit", "chief_complaint": None, "preliminary_assessment": None,
            "medications": [], "ordered_tests": [], "lifestyle_and_followup": [],
            "patient_summary": "You saw the doctor.", "simplified_terms": []}
    return base | over


def med(name, evidence, context="prescribed", dosage=None, frequency=None, duration=None) -> dict:
    return {"name": name, "dosage": dosage, "frequency": frequency, "route": None, "duration": duration,
            "instructions": None, "context": context, "evidence": evidence}


def chat_answer(v: dict, finish: str = "stop") -> dict:
    return {"model": "test-model", "usage": {"prompt_tokens": 100, "completion_tokens": 50},
            "choices": [{"finish_reason": finish, "message": {"content": json.dumps(v, ensure_ascii=False)}}]}


def diarized(*turns: tuple[str, str]) -> dict:
    return {"text": " ".join(t for _, t in turns), "duration": 42.0,
            "segments": [{"speaker": s, "text": t, "start": i * 5.0, "end": i * 5.0 + 4} for i, (s, t) in
                         enumerate(turns)]}
