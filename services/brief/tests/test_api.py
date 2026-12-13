"""HTTP behaviour: key check, JSON and PDF answers, errors that echo nothing, logs without patient data."""

from __future__ import annotations

import base64
import logging

import pytest
from brief.config import Settings
from brief.translate import gemini, translator
from brief_helpers import H, brief_client, request_for
from patients import PATIENTS

P3 = next(p for p in PATIENTS if p.pid == "p03_mixed_both")
P10 = next(p for p in PATIENTS if p.pid == "p10_empty")
URL = "/api/v1/ai/visit-brief"


def _body(p, **opt):
    return request_for(p, **opt).model_dump(mode="json")


def test_health():
    r = brief_client().get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_key_required():
    c = brief_client()
    assert c.post(URL, json=_body(P3)).status_code == 401
    assert c.post(URL, json=_body(P3), headers={"X-Internal-API-Key": "wrong"}).status_code == 401


def test_no_key_configured_means_401(monkeypatch):
    from brief.main import create_app
    from fastapi.testclient import TestClient
    c = TestClient(create_app(Settings(_env_file=None)))
    assert c.post(URL, json=_body(P3), headers=H).json()["error_code"] == "unauthorized"


def test_json_answer_has_content_and_pdf():
    r = brief_client().post(URL, json=_body(P3), headers=H)
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["status"] == "success" and j["pages"] >= 2
    assert base64.b64decode(j["pdf_base64"]).startswith(b"%PDF")
    assert j["content"]["language"] == "both"
    assert r.headers["x-request-id"]


def test_pdf_answer():
    r = brief_client().post(URL + "?format=pdf", json=_body(P3), headers=H)
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf" and r.content.startswith(b"%PDF")
    assert r.headers["cache-control"] == "no-store"


def test_translation_off_by_default():
    j = brief_client().post(URL, json=_body(P3), headers=H).json()
    assert all(x["translation"] is None and not x["translation_failed"] for x in j["content"]["patient_text"])


def test_mock_translation():
    j = brief_client(translate_provider="mock").post(URL, json=_body(P3), headers=H).json()
    texts = j["content"]["patient_text"]
    assert {x["translation_language"] for x in texts} == {"en", "ar"}
    assert all(x["original"] for x in texts)  # the original is always kept


def test_patient_can_switch_translation_off():
    j = brief_client(translate_provider="mock").post(URL, json=_body(P3, translate=False), headers=H).json()
    assert all(x["translation"] is None for x in j["content"]["patient_text"])


def test_translation_failure_shows_original_only():
    s = Settings(_env_file=None, translate_provider="gemini", gemini_api_key="x", translate_paid_key=True)
    run = translator(s, True)
    assert run("مرحبا", "en") is None  # the network is blocked in tests: failure, no exception
    j = brief_client(translate_provider="gemini", gemini_api_key="x", translate_paid_key=True).post(
        URL, json=_body(P3), headers=dict(H) | {"X-Patient-Consent": "ai,abroad"}).json()
    assert all(x["translation_failed"] and x["translation"] is None for x in j["content"]["patient_text"])


def test_gemini_needs_a_confirmed_paid_key():
    s = Settings(_env_file=None, translate_provider="gemini", gemini_api_key="x")
    assert translator(s, True) is None
    j = brief_client(translate_provider="gemini", gemini_api_key="x").post(URL, json=_body(P3), headers=H).json()
    assert all(x["translation"] is None and not x["translation_failed"] for x in j["content"]["patient_text"])


def test_gemini_without_key_does_not_call_out():
    assert gemini(Settings(_env_file=None, translate_provider="gemini"))("hello", "ar") is None


def test_nothing_to_show():
    r = brief_client().post(URL, json=_body(P10), headers=H)
    assert r.status_code == 422 and r.json()["error_code"] == "nothing_to_show"


def test_validation_error_echoes_no_values():
    body = _body(P3)
    body["patient"]["reason"] = "SECRET-SYMPTOM " * 100  # too long
    r = brief_client().post(URL, json=body, headers=H)
    assert r.status_code == 422 and "SECRET" not in r.text and "patient.reason" in r.text


def test_body_size_cap():
    r = brief_client(max_body_bytes=1000).post(URL, json=_body(P3), headers=H)
    assert r.status_code == 413


def test_logs_hold_no_patient_data(caplog):
    body = _body(P3)
    body["patient"]["reason"] = "UNIQUE-REASON-TEXT"
    log = logging.getLogger("brief")
    log.addHandler(caplog.handler)
    try:
        with caplog.at_level(logging.INFO, logger="brief"):
            r = brief_client(translate_provider="mock").post(URL, json=body, headers=H)
    finally:
        log.removeHandler(caplog.handler)
    assert r.status_code == 200
    text = caplog.text
    assert "event=brief_built" in text
    for secret in ("UNIQUE-REASON-TEXT", "Hemoglobin", "12.1", "Ferrous", "Fictional Lab"):
        assert secret not in text


def test_gemini_never_sees_identifiers_and_gets_them_back(monkeypatch):
    sent = {}

    class Answer:
        def raise_for_status(self) -> None: ...

        def json(self) -> dict:
            prompt = sent["body"]["contents"][0]["parts"][0]["text"]
            masked = prompt.rsplit("\n\n", 1)[1]
            out = masked.replace("My name is", "اسمي").replace("call me on", "اتصل بي على").replace(
                "about my headache", "بخصوص الصداع")
            return {"candidates": [{"content": {"parts": [{"text": out}]}}]}

    def post(url, json, headers, timeout):
        sent["body"] = json
        return Answer()

    monkeypatch.setattr("brief.translate.httpx.post", post)
    s = Settings(_env_file=None, translate_provider="gemini", gemini_api_key="x", translate_paid_key=True)
    run = translator(s, True, known=["Test Person"])
    out = run("My name is Test Person, call me on 0551234567 about my headache.", "ar")
    prompt = sent["body"]["contents"][0]["parts"][0]["text"]
    assert "Test Person" not in prompt and "0551234567" not in prompt and "[P1]" in prompt
    assert out == "اسمي Test Person, اتصل بي على 0551234567 بخصوص الصداع."


def test_translation_that_loses_a_placeholder_is_dropped(monkeypatch):
    class Answer:
        def raise_for_status(self) -> None: ...

        def json(self) -> dict:
            return {"candidates": [{"content": {"parts": [{"text": "اتصل بي"}]}}]}

    monkeypatch.setattr("brief.translate.httpx.post", lambda *a, **k: Answer())
    s = Settings(_env_file=None, translate_provider="gemini", gemini_api_key="x", translate_paid_key=True)
    assert translator(s, True)("call me on 0551234567", "ar") is None


@pytest.mark.parametrize(("consent", "translated"), [(None, False), ("store", False), ("store,ai", False),
                                                     ("store,ai,abroad", True)])
def test_translation_needs_consent(monkeypatch, consent, translated):
    calls = []

    class Answer:
        def raise_for_status(self) -> None: ...

        def json(self) -> dict:
            return {"candidates": [{"content": {"parts": [{"text": "a translation in English"}]}}]}

    monkeypatch.setattr("brief.translate.httpx.post", lambda *a, **k: calls.append(1) or Answer())
    headers = dict(H) | ({"X-Patient-Consent": consent} if consent is not None else {})
    j = brief_client(translate_provider="gemini", gemini_api_key="x", translate_paid_key=True).post(
        URL, json=_body(P3), headers=headers).json()
    assert bool(calls) is translated
    assert any(x["translation"] for x in j["content"]["patient_text"]) is translated


def test_bad_consent_header_is_rejected():
    r = brief_client().post(URL, json=_body(P3), headers=dict(H) | {"X-Patient-Consent": "all"})
    assert r.status_code == 422


def test_document_list_says_how_each_copy_arrived():
    import pymupdf

    body = _body(P3)
    body["record"]["documents"][0]["source"] = {"provided_by": "patient", "channel": "whatsapp",
                                                "received_at": "2026-12-01"}
    j = brief_client().post(URL, json=body, headers=H).json()
    docs = j["content"]["appendix"]["documents"]
    assert docs[0]["channel"] == "whatsapp" and all(d["channel"] is None for d in docs[1:])
    text = "".join(p.get_text() for p in pymupdf.open(stream=base64.b64decode(j["pdf_base64"]), filetype="pdf"))
    assert "via WhatsApp" in text
