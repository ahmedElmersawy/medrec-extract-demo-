"""PDPL: names and ID numbers in the page text never reach the model (the lab content does), and nothing reaches
the model without the patient's consent."""

from __future__ import annotations

from pathlib import Path

import pytest
import svc_docs as d
from app.services import extractor
from app.services.filetype import detect
from app.services.llm.base import (
    CallContext,
    LLMCallResult,
    LLMExtraction,
    LLMProvider,
    Usage,
)
from svc_helpers import LAB_EXTRACTION, make_settings

PAGE = ("Synthetic Lab - Laboratory Report\n"
        "Patient Name: Test Person Alpha    Age: 45 Y    Sex: M\n"
        "MRN: 00123456    Date: 15/03/2026\n"
        "National ID: 1023456789    Mobile: 0551234567\n"
        "Referring Doctor: Dr. Sample Beta\n"
        "Test            Result    Unit     Reference\n"
        "Hemoglobin      13.5      g/dL     13.0 - 17.0\n"
        "WBC             13.8      x10^9/L  4.0 - 11.0   H\n"
        "Glucose fasting 95        mg/dL    70 - 99\n"
        "Creatinine      0.9       mg/dL    0.7 - 1.3\n")
SECRETS = ["Test Person Alpha", "00123456", "1023456789", "0551234567", "Sample Beta"]
CTX = CallContext(request_id="r", doc_sha256="x", include_raw_text=False, profile="v1.1")


class Recorder(LLMProvider):
    name, text_model, vision_model = "anthropic", "m", "m"

    def __init__(self) -> None:
        self.sent: list[str] = []

    def extract_from_text(self, inp, ctx):
        self.sent += [t for _, t in inp.pages]
        return LLMCallResult(LLMExtraction.model_validate(LAB_EXTRACTION), Usage(model="m"))

    def extract_from_images(self, inp, ctx):
        raise AssertionError("this test document has a text layer")


def _run(**kw: object) -> tuple[Recorder, object]:
    s = make_settings(**kw)
    data = d.pdf([PAGE])
    det = detect(data, max_bytes=s.max_file_bytes, max_pages=s.max_pages, max_megapixels=s.max_image_megapixels)
    rec = Recorder()
    return rec, extractor.extract(data, det, rec, s, CTX)


def test_identifiers_are_removed_before_the_model():
    rec, res = _run()
    sent = "\n".join(rec.sent)
    assert sent and not [x for x in SECRETS if x in sent]
    for kept in ("Hemoglobin", "13.5", "g/dL", "13.0 - 17.0", "15/03/2026", "Synthetic Lab"):
        assert kept in sent
    assert res.identifiers_masked == 5
    assert "Test Person Alpha" in res.page_texts[1]  # the patient's own copy keeps the original text


def test_masking_can_be_switched_off_for_evaluation():
    rec, res = _run(deid_text=False)
    assert "Test Person Alpha" in "\n".join(rec.sent) and res.identifiers_masked == 0


# ---- consent (PDPL): nothing goes to the model without the patient's "ai" and "abroad" switches ----

def _client(**kw: object):
    from app.main import create_app
    from app.services.llm import ProviderChoice
    from fastapi.testclient import TestClient

    rec = Recorder()
    app = create_app(make_settings(**kw), provider=rec)
    app.state.choice = ProviderChoice("anthropic", "anthropic", False, "m", "m")
    return TestClient(app), rec


def _post(client, consent: str | None):
    headers = {"X-Internal-API-Key": "test-internal-key-123"}
    if consent is not None:
        headers["X-Patient-Consent"] = consent
    return client.post("/api/v1/ai/ingest-upload", files={"file": ("r.pdf", d.pdf([PAGE]))}, headers=headers)


@pytest.mark.parametrize(("consent", "missing"), [(None, "processing by AI"), ("", "processing by AI"),
                                                   ("store", "processing by AI"), ("store,ai", "outside Saudi")])
def test_no_model_call_without_consent(consent, missing):
    client, rec = _client()
    r = _post(client, consent)
    assert r.status_code == 403 and r.json()["error_code"] == "ai_consent_required"
    assert missing in r.json()["message"] and rec.sent == []


def test_model_call_with_consent():
    client, rec = _client()
    r = _post(client, "ai, Abroad ,store")
    assert r.status_code == 200 and rec.sent


def test_provider_in_saudi_arabia_needs_only_ai():
    client, _ = _client(ai_provider_abroad=False)
    assert _post(client, "ai").status_code == 200


def test_unknown_consent_value_is_rejected():
    client, rec = _client()
    r = _post(client, "ai,everything")
    assert r.status_code == 422 and rec.sent == []


def test_fhir_is_read_by_code_without_consent():
    client, rec = _client()
    fhir = (Path(__file__).resolve().parents[1] / "samples" / "fhir_lab_and_meds_synthetic.json").read_bytes()
    r = client.post("/api/v1/ai/ingest-fhir", content=fhir, headers={
        "X-Internal-API-Key": "test-internal-key-123", "Content-Type": "application/fhir+json"})
    assert r.status_code == 200 and rec.sent == []
