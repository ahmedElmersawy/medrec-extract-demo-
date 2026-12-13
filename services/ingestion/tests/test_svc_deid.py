"""PDPL: names and ID numbers in the page text never reach the model; the lab content does."""

from __future__ import annotations

import svc_docs as d
from app.services import extractor
from app.services.filetype import detect
from app.services.llm.base import CallContext, LLMCallResult, LLMExtraction, LLMProvider, Usage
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
