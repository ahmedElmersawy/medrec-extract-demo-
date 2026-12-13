"""Endpoint rules: consent, auth, audio checks, mock answer, language choice, URL endpoint, logs."""

from __future__ import annotations

import logging

from scribe.mock import SAMPLE
from scribe_helpers import H, client, upload, wav


def test_needs_key_and_consent():
    c = client()
    r = c.post("/api/v1/ai/ingest-consultation-upload", files={"file": ("v.wav", wav(), "audio/wav")},
               data={"consent_confirmed": "true"})
    assert r.status_code == 401
    r = upload(c, consent_confirmed=False)
    assert r.status_code == 422 and r.json()["error_code"] == "consent_required"


def test_audio_checks_by_bytes():
    c = client()
    assert upload(c, b"").json()["error_code"] == "empty_file"
    r = upload(c, b"%PDF-1.4 not audio")
    assert r.status_code == 415 and r.json()["error_code"] == "unsupported_media_type"
    big = client(max_audio_mb=0.001)
    assert upload(big, wav(2)).status_code == 413
    for head in (b"OggS\0\0", b"\x1a\x45\xdf\xa3\0\0", b"\0\0\0\x20ftypM4A \0", b"ID3\x04\0", b"#!AMR\n\0"):
        assert upload(c, head + b"\0" * 64).status_code == 200, head


def test_mock_answer_is_marked_and_follows_language_choice():
    c = client()
    d = upload(c).json()
    assert d["processing"]["mock"] is True and "mock_provider" in d["review_reasons"] and d["needs_review"]
    assert d["explanations"]["language"] == "ar"  # auto: the sample visit is mostly Arabic
    assert d["language"] == "ar"  # mostly Arabic; a few English medicine names
    assert [m["name"] for m in d["medications"]] == ["Esomeprazole", "Panadol"]
    assert d["medications"][0]["speaker_role"] == "doctor" and d["medications"][1]["speaker_role"] == "patient"
    assert len(d["transcript"]["segments"]) == len(SAMPLE)
    en = upload(c, summary_language="en", include_transcript=False).json()
    assert en["explanations"]["language"] == "en" and en["transcript"] is None
    assert "not medical advice" in en["explanations"]["notice"]


def test_approach_override_only_when_allowed():
    c = client(allow_approach_override=True)
    assert upload(c, approach="A").json()["processing"]["approach"] == "A"
    c = client()
    assert upload(c, approach="A").json()["processing"]["approach"] == "B"


def test_url_endpoint_rules():
    c = client()
    body = {"audio_url": "https://files.example.com/v.m4a", "consent_confirmed": True}
    r = c.post("/api/v1/ai/ingest-consultation", json=body, headers=H)
    assert r.status_code == 400 and r.json()["error_code"] == "url_not_allowed"
    assert "files.example.com" not in r.text
    c.app.state.fetch = lambda url, s: wav()
    assert c.post("/api/v1/ai/ingest-consultation", json=body, headers=H).status_code == 200
    r = c.post("/api/v1/ai/ingest-consultation", json=body | {"consent_confirmed": False}, headers=H)
    assert r.json()["error_code"] == "consent_required"


def test_health_and_logs_carry_no_text(caplog):
    c = client()
    assert c.get("/health").json()["stt_provider"] == "mock"
    with caplog.at_level(logging.INFO, logger="scribe"):
        upload(c)
    logged = " ".join(r.getMessage() for r in caplog.records)
    assert "consultation_processed" in logged
    for _, text in SAMPLE:
        assert text[:12] not in logged
    assert "Esomeprazole" not in logged


def test_provider_not_configured():
    c = client(stt_provider="openai")
    r = upload(c)
    assert r.status_code == 503 and r.json()["error_code"] == "provider_not_configured"


# ---- PDPL consent: with a real provider, nothing is sent without the patient's "ai" and "abroad" switches ----

def _no_call(request):
    raise AssertionError("no provider may be called without consent")


def test_real_provider_needs_ai_and_abroad_consent():
    c = client(_no_call, stt_provider="openai", openai_api_key="x")
    for consent, missing in ((None, "processing by AI"), ("store", "processing by AI"), ("ai", "outside Saudi")):
        r = upload(c, consent=consent)
        assert r.status_code == 403 and r.json()["error_code"] == "ai_consent_required"
        assert missing in r.json()["message"]


def test_provider_in_saudi_arabia_needs_only_ai():
    import httpx
    calls = []
    c = client(lambda req: calls.append(1) or httpx.Response(500), stt_provider="openai", openai_api_key="x",
               ai_provider_abroad=False)
    assert upload(c, consent="store").status_code == 403 and not calls
    assert upload(c, consent="ai").status_code != 403 and calls  # consent passes; the stand-in provider fails


def test_url_endpoint_checks_consent_before_fetching():
    c = client(_no_call, stt_provider="openai", openai_api_key="x")
    c.app.state.fetch = lambda url, s: (_ for _ in ()).throw(AssertionError("fetched without consent"))
    body = {"audio_url": "https://files.example.com/visit.wav", "consent_confirmed": True}
    r = c.post("/api/v1/ai/ingest-consultation", json=body, headers={"X-Internal-API-Key": H["X-Internal-API-Key"]})
    assert r.status_code == 403 and r.json()["error_code"] == "ai_consent_required"


def test_stand_in_providers_need_no_consent():
    assert upload(client(), consent=None).status_code == 200


def test_unknown_consent_switch_is_rejected():
    assert upload(client(), consent="ai,everything").status_code == 422
