"""Questions answered by code (assistant/intents.py and assistant/answers.py): small talk, admin, needs a doctor,
summary, imaging pictures and charts. None of them calls the model, except the summary (which has its own
fallback). Every patient here is made up."""

from __future__ import annotations

import pytest
from as_helpers import Scripted, as_client, body
from assistant import intents

URL = "/api/v1/ai/chat"
H = {"X-Internal-API-Key": "test-internal-key", "X-Patient-Consent": "store,ai,abroad"}


def ask(q, lang="en", answerer=None, **kw):
    spy = answerer or Scripted(fail="should_not_be_called")
    r = as_client(spy).post(URL, json=body(q, lang, **kw), headers=H)
    assert r.status_code == 200, r.text
    return r.json(), spy


@pytest.mark.parametrize("q,lang,kind", [
    ("hello", "en", "greeting"), ("Hi there!", "en", "greeting"), ("good morning, how are you?", "en", "greeting"),
    ("السلام عليكم", "ar", "greeting"), ("مرحبا", "ar", "greeting"), ("thanks a lot", "en", "thanks"),
    ("شكرا", "ar", "thanks"), ("bye", "en", "goodbye"), ("What can you do?", "en", "capabilities"),
    ("help", "en", "capabilities"), ("وش تقدر تسوي؟", "ar", "capabilities")])
def test_small_talk_gets_a_fixed_reply_without_the_model(q, lang, kind):
    assert intents.small_talk(q) == kind
    out, spy = ask(q, lang)
    assert out["answer_type"] == "chat" and out["citations"] == [] and not spy.asks and out["chart"] is None


@pytest.mark.parametrize("q", ["Hi, what was my last HbA1c?", "hello my HbA1c please", "thanks, and my LDL?"])
def test_a_greeting_with_a_question_is_a_question(q):
    assert intents.small_talk(q) is None


@pytest.mark.parametrize("q,lang", [("Can you book an appointment for me?", "en"),
                                    ("Please refill my metformin prescription", "en"),
                                    ("Message my doctor", "en"), ("احجز لي موعد", "ar")])
def test_admin_requests_are_declined_politely(q, lang):
    out, spy = ask(q, lang)
    assert out["answer_type"] == "chat" and not spy.asks


def test_a_result_question_for_the_doctor_shows_what_the_documents_say():
    out, spy = ask("Is my HbA1c normal?")
    assert out["answer_type"] == "needs_doctor" and not spy.asks
    assert out["answer"].startswith("Only your doctor can say what this means for you")
    assert "6.9 %" in out["answer"] and "10 December 2026" in out["answer"] and "4.0 - 5.6" in out["answer"]
    assert out["citations"][0]["document_id"] == "doc_lab_1210"
    ar, _ = ask("هل السكر التراكمي عندي طبيعي؟", "ar")
    assert ar["answer_type"] == "needs_doctor" and "6.9" in ar["answer"] and "طبيب" in ar["answer"]


@pytest.mark.parametrize("q,kind", [("Should I stop taking Metformin?", "treatment"),
                                    ("What are the side effects of atorvastatin?", "side_effects"),
                                    ("Can I take ibuprofen with metformin?", "side_effects"),
                                    ("What disease do I have?", "diagnosis"), ("Do I need knee surgery?", "treatment"),
                                    ("Is the lung nodule cancer?", "treatment"),
                                    ("ما هي الأعراض الجانبية للميتفورمين؟", "side_effects")])
def test_treatment_side_effect_and_diagnosis_questions_need_the_doctor(q, kind):
    assert intents.needs_doctor_kind(q) == kind
    out, spy = ask(q, "ar" if any("؀" <= c <= "ۿ" for c in q) else "en")
    assert out["answer_type"] == "needs_doctor" and not spy.asks


def test_a_medicine_question_for_the_doctor_lists_the_medicine_as_written():
    out, _ = ask("Should I stop taking Metformin?")
    assert "Metformin 500 mg" in out["answer"] and out["citations"][0]["document_id"] == "doc_rx_1001"


@pytest.mark.parametrize("q,lang", [("Give me a brief of my record", "en"), ("summarize my record", "en"),
                                    ("quick overview please", "en"), ("أعطني ملخص سجلي", "ar")])
def test_summary_questions_get_the_record_summary(q, lang):
    out, _ = ask(q, lang)  # the model fails here: the summary is written by code, never "unavailable"
    assert out["answer_type"] == "from_record" and out["citations"]
    assert ("Penicillin" in out["answer"]) and ("6.9" in out["answer"])


def test_a_chart_lists_every_result_oldest_first_and_cites_each():
    out, spy = ask("Show my HbA1c as a graph")
    assert out["answer_type"] == "from_record" and not spy.asks
    c = out["chart"]
    assert c["kind"] == "test" and c["name"] == "HbA1c" and c["unit"] == "%" and c["reference_range"] == "4.0 - 5.6"
    assert [p["number"] for p in c["points"]] == [7.8, 6.9] and [p["flag"] for p in c["points"]] == ["H", "H"]
    assert [p["citations"] for p in c["points"]] == [[1], [2]]
    assert out["answer"].index("7.8 %") < out["answer"].index("6.9 %")


def test_a_chart_of_a_vital_and_arabic_test_names():
    out, _ = ask("Graph my blood pressure")
    assert out["chart"]["kind"] == "vital" and out["chart"]["points"][0]["value"] == "132"
    out, _ = ask("ارسم السكر التراكمي", "ar")
    assert out["chart"]["name"] == "HbA1c"


def test_a_graph_of_nothing_named_asks_which_test():
    out, _ = ask("Draw me a graph")
    assert out["answer_type"] == "chat" and "HbA1c" in out["answer"]


def test_a_graph_of_a_test_not_in_the_record_goes_to_the_model():
    out, spy = ask("Show my TSH trend", answerer=Scripted(lambda a: {"answer_type": "not_in_record",
                                                                       "sentences": []}))
    assert out["answer_type"] == "not_in_record" and len(spy.asks) == 1


def test_asking_to_see_images_lists_the_imaging_reports():
    rec = body("x")["record"]
    rec["documents"].append({"document_id": "doc_xray", "date": "2026-04-20", "document_type": "radiology_report",
                             "organization": "Fictional Imaging (synthetic)"})
    out, spy = ask("Can I see my chest X-ray images?", rec=rec)
    assert out["answer_type"] == "from_record" and not spy.asks
    assert out["citations"][0]["document_id"] == "doc_xray" and "cannot look at the images" in out["answer"]
    assert intents.images("show me my x-ray") and not intents.images("What did my chest X-ray show?")
    out, _ = ask("Show me my MRI pictures")  # no imaging report in this record
    assert out["answer_type"] == "not_in_record"


def test_tests_are_named_by_everyday_and_partial_names():
    rec = body("x")["record"]
    from assistant.schemas import InRecord
    r = InRecord.model_validate(rec)
    assert [t.name for t in intents.tests_named("what was my A1c", r)] == ["HbA1c"]
    assert [t.name for t in intents.tests_named("my LDL please", r)] == ["LDL cholesterol"]
    assert intents.tests_named("my potassium", r) == []
