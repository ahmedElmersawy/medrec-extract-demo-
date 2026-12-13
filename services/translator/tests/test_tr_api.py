"""The endpoint: auth, contract, values copied unchanged, AI text checked, model failures degrade safely."""

from __future__ import annotations

import logging

import pytest
from tr_helpers import H, tr_client
from translator.errors import ProviderFailed
from translator.llm.base import Answer, AnswerItem, AskItem, Explainer, ExplainResult

URL = "/api/v1/ai/translate-report"

REPORT = {
    "status": "success", "request_id": "x", "extraction_method": "text_layer",
    "document_type": "laboratory_report", "organization": "Patient Name Clinic", "raw_text": "SECRET RAW TEXT",
    "labs": [
        {"test_name": "Hemoglobin", "value": "17.2", "unit": "g/dL", "reference_range": "12-16", "flag": "H", "page": 1},
        {"test_name": "Glucose", "value": "90", "unit": "mg/dL", "reference_range": "70-100", "flag": None, "page": 1},
        {"test_name": "Ferritin", "value": "40", "unit": "ng/mL", "reference_range": "M: 30-400 F: 15-150",
         "flag": None, "page": 2},
    ],
    "medications": [{"name": "Amoxicillin", "dosage": "500 mg", "frequency": "1+0+1", "page": 1}],
    "needs_review": False, "review_reasons": [], "warnings": [],
}


class Recorder(Explainer):
    name = "recorder"
    model = "rec-1"

    def __init__(self, answer: dict[str, tuple[str | None, str | None]] | None = None, fail: str | None = None):
        self.seen: list[AskItem] = []
        self.answer = answer or {}
        self.fail = fail

    def explain(self, items, language):
        self.seen = items
        if self.fail:
            raise ProviderFailed(self.fail)
        return ExplainResult(Answer(items=[AnswerItem(item_id=k, about=a, general_context=c)
                                           for k, (a, c) in self.answer.items()]), self.model, 10, 20)


def test_needs_key(client):
    assert client.post(URL, json={"report": REPORT, "language": "en"}).status_code == 401
    r = client.post(URL, json={"report": REPORT, "language": "en"}, headers={"X-Internal-API-Key": "wrong"})
    assert r.status_code == 401 and r.json()["error_code"] == "unauthorized"


def test_mock_end_to_end(client):
    r = client.post(URL, json={"report": REPORT, "language": "en", "document_id": "d1"}, headers=H)
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["content_label"] == "ai_interpretation" and j["document_id"] == "d1"
    assert [l["position"] for l in j["labs"]] == ["above_range", "within_range", "not_compared"]
    assert j["labs"][2]["not_compared_reason"] == "range_depends_on_group"
    assert j["overview"] == {**j["overview"], "labs_total": 3, "above_range": 1, "within_range": 1, "not_compared": 1}
    assert j["labs"][0]["general_context"] and j["labs"][1]["general_context"] is None
    assert j["medications"][0]["about_medicine"] and j["medications"][0]["explanation_source"] == "ai"
    assert "doctor" in j["disclaimer"]
    # source items are copied unchanged
    assert j["labs"][0]["source"] == REPORT["labs"][0]
    assert j["medications"][0]["source"]["dosage"] == "500 mg"
    # nothing else from the report is echoed
    assert "SECRET RAW TEXT" not in r.text and "Patient Name Clinic" not in r.text


def test_arabic(client):
    j = client.post(URL, json={"report": REPORT, "language": "ar"}, headers=H).json()
    assert "طبيبك" in j["disclaimer"]
    assert j["labs"][0]["position_text"].startswith("نتيجتك أعلى")


def test_model_sees_names_only():
    rec = Recorder()
    tr_client(rec).post(URL, json={"report": REPORT, "language": "en"}, headers=H)
    sent = " ".join(i.model_dump_json() for i in rec.seen)
    for secret in ("17.2", "12-16", "500 mg", "1+0+1", "Patient Name Clinic", "SECRET"):
        assert secret not in sent
    assert {i.item_id for i in rec.seen} == {"lab-0", "lab-1", "lab-2", "med-0"}


def test_unsafe_ai_text_is_dropped():
    rec = Recorder({
        "lab-0": ("Hemoglobin carries oxygen in red blood cells around the whole body.",
                  "You have polycythaemia and should see a specialist about it."),
        "lab-1": ("Glucose is sugar; your 90 is fine and healthy for your age.", None),
        "med-0": ("Amoxicillin is an antibiotic used to treat some bacterial infections.", None),
        "lab-99": ("Injected extra item that was never asked for by the service.", None),
    })
    j = tr_client(rec).post(URL, json={"report": REPORT, "language": "en"}, headers=H).json()
    lab0, lab1 = j["labs"][0], j["labs"][1]
    assert lab0["about_test"] and lab0["general_context"] is None          # context rejected, about kept
    assert lab1["about_test"] is None and lab1["explanation_source"] == "none"  # number in text
    assert j["labs"][2]["explanation_source"] == "none"                     # model gave nothing
    assert j["medications"][0]["explanation_source"] == "ai"
    assert any(w.startswith("ai_text_rejected: 2") for w in j["warnings"])
    assert "Injected" not in str(j)


def test_context_only_for_out_of_range():
    rec = Recorder({"lab-1": ("Glucose is a sugar the body uses for energy every day.",
                              "A result outside the range can have different causes. Discuss it with your doctor.")})
    j = tr_client(rec).post(URL, json={"report": REPORT, "language": "en"}, headers=H).json()
    assert j["labs"][1]["general_context"] is None


def test_model_failure_still_answers():
    j = tr_client(Recorder(fail="provider_timeout")).post(URL, json={"report": REPORT, "language": "en"},
                                                          headers=H).json()
    assert j["status"] == "success"
    assert all(l["explanation_source"] == "none" for l in j["labs"])
    assert j["labs"][0]["position"] == "above_range" and j["labs"][0]["position_text"]
    assert "ai_explanations_unavailable: provider_timeout" in j["warnings"]


def test_unreviewed_extraction_is_marked(client):
    j = client.post(URL, json={"report": {**REPORT, "needs_review": True}, "language": "en"}, headers=H).json()
    assert j["based_on_unreviewed_extraction"] is True
    assert "read incorrectly" in j["disclaimer"]


def test_empty_report(client):
    j = client.post(URL, json={"report": {"document_type": "radiology_report", "labs": [], "medications": []},
                               "language": "en"}, headers=H).json()
    assert j["overview"]["labs_total"] == 0
    assert any(w.startswith("nothing_to_explain") for w in j["warnings"])


def test_limits_and_validation():
    c = tr_client(max_labs=2)
    r = c.post(URL, json={"report": REPORT, "language": "en"}, headers=H)
    assert r.status_code == 413 and r.json()["error_code"] == "too_many_items"
    r = c.post(URL, json={"report": REPORT, "language": "fr"}, headers=H)
    assert r.status_code == 422 and "Hemoglobin" not in r.text
    r = tr_client(max_body_bytes=300).post(URL, json={"report": REPORT, "language": "en"}, headers=H)
    assert r.status_code == 413 and r.json()["error_code"] == "request_too_large"


def test_logs_have_no_report_content(client, caplog):
    lg = logging.getLogger("translator")
    lg.propagate = True
    try:
        with caplog.at_level(logging.INFO, logger="translator"):
            client.post(URL, json={"report": REPORT, "language": "en"}, headers=H)
    finally:
        lg.propagate = False
    text = caplog.text
    assert "event=translated" in text
    for secret in ("Hemoglobin", "17.2", "Amoxicillin", "oxygen", "Patient Name"):
        assert secret not in text


def test_health(client):
    j = client.get("/health").json()
    assert j["provider"] == "mock" and j["provider_fallback_to_mock"] is False


def test_missing_key_falls_back_to_mock():
    j = tr_client(llm_provider="anthropic").get("/health").json()
    assert j["provider"] == "mock" and j["provider_fallback_to_mock"] is True


@pytest.mark.parametrize("consent", [None, "store", "ai"])
def test_no_ai_text_without_consent(consent):
    rec = Recorder()
    headers = {"X-Internal-API-Key": H["X-Internal-API-Key"]} | ({"X-Patient-Consent": consent} if consent else {})
    j = tr_client(rec).post(URL, json={"report": REPORT, "language": "en"}, headers=headers).json()
    assert rec.seen == [] and "ai_explanations_unavailable: no_patient_consent" in j["warnings"]
    assert len(j["labs"]) == 3  # every fact is still there


def test_provider_in_saudi_arabia_needs_only_ai():
    rec = Recorder()
    headers = {"X-Internal-API-Key": H["X-Internal-API-Key"], "X-Patient-Consent": "ai"}
    tr_client(rec, ai_provider_abroad=False).post(URL, json={"report": REPORT, "language": "en"}, headers=headers)
    assert rec.seen
