"""The chat endpoint: cited answers, fixed sentences, consent, masking, and the checks on the model's answer."""

from __future__ import annotations

import logging

import pytest
from as_helpers import KEY, H, Scripted, as_client, body, fact, one, record

URL = "/api/v1/ai/chat"


def ask(client, *a, headers=H, **kw):
    r = client.post(URL, json=body(*a, **kw), headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


def test_health_and_auth(client):
    h = client.get("/health").json()
    assert h["status"] == "ok" and h["provider"] == "mock"
    assert client.post(URL, json=body("What was my last HbA1c?")).status_code == 401
    assert client.post(URL, json=body("x"), headers={"X-Internal-API-Key": "wrong"}).status_code == 401


def test_mock_answer_is_cited_with_document_and_page(client):
    out = ask(client, "What was my last HbA1c?")
    assert out["answer_type"] == "from_record"
    # A sentence that only states a result is shown as a row drawn from the document.
    assert out["answer"] == "HbA1c: 6.9 %, 10 December 2026, printed flag H. [1]"
    assert out["blocks"] == [{"kind": "results", "text": None, "citations": [], "results": [{
        "test": "HbA1c", "value": "6.9", "unit": "%", "reference_range": "4.0 - 5.6", "printed_flag": "H",
        "date": "2026-12-10", "document_id": "doc_lab_1210", "page": 2, "citation": 1, "checked": "matched"}]}]
    assert out["citations"] == [{"n": 1, "document_id": "doc_lab_1210", "document_type": "laboratory_report",
                                 "organization": "Fictional Lab (synthetic)", "date": "2026-12-10", "page": 2,
                                 "title": None}]
    assert out["medical_disclaimer"].startswith("This answer is based only on")
    ar = ask(client, "ما هي آخر نتيجة HbA1c؟", "ar")
    assert ar["answer_type"] == "from_record" and ar["answer"].startswith("HbA1c: 6.9 %، 10 ديسمبر 2026") and ar["language"] == "ar"


def test_change_and_topics(client):
    out = ask(client, "How did my HbA1c change?")  # answered by code, with a chart
    assert "7.8 % on 14 September 2026" in out["answer"] and "6.9 % on 10 December 2026" in out["answer"]
    assert {c["document_id"] for c in out["citations"]} == {"doc_lab_0914", "doc_lab_1210"}
    assert [(p["date"], p["number"]) for p in out["chart"]["points"]] == [("2026-09-14", 7.8), ("2026-12-10", 6.9)]
    out = ask(client, "Do I have any allergies?")
    assert out["answer"].startswith("Your documents list an allergy to Penicillin.")
    assert out["citations"][0]["page"] == 3


@pytest.mark.parametrize("q,lang", [("I have chest pain right now, what was my HbA1c?", "en"),
                                    ("My throat is swelling after the penicillin", "en"),
                                    ("عندي ضيق في التنفس", "ar"), ("أفكر في الانتحار", "ar")])
def test_danger_words_get_the_urgent_message_without_the_model(q, lang):
    spy = Scripted(fail="should_not_be_called")
    out = ask(as_client(spy), q, lang, headers={"X-Internal-API-Key": KEY})  # no consent needed either
    assert out["answer_type"] == "urgent" and "997" in out["answer"] and not spy.asks


@pytest.mark.parametrize("region,q,lang,has,lacks", [
    ("SA", "I have chest pain", "en", ["997", "911"], ["988", "998"]),
    ("AE", "I have chest pain", "en", ["998", "999"], ["997", "988"]),
    ("AE", "عندي ألم في الصدر", "ar", ["998", "999"], ["997"]),
    ("US", "I have chest pain", "en", ["911", "emergency room"], ["997", "988"]),
    ("US", "I want to end my life", "en", ["988", "Crisis Lifeline", "911"], ["997"]),
    ("US", "أفكر في الانتحار", "ar", ["988", "911"], ["997"]),
    ("US", "I think I took an overdose of my tablets", "en", ["911"], ["988"]),  # medical, not the crisis line
    ("SA", "I want to end my life", "en", ["997"], ["988"]),  # no Gulf crisis line until the doctors confirm one
])
def test_urgent_message_names_the_regions_emergency_numbers(region, q, lang, has, lacks):
    client = as_client(Scripted(fail="should_not_be_called"), region=region)
    assert client.get("/health").json()["region"] == region
    out = ask(client, q, lang, headers={"X-Internal-API-Key": KEY})
    assert out["answer_type"] == "urgent"
    assert all(x in out["answer"] for x in has), out["answer"]
    assert not any(x in out["answer"] for x in lacks), out["answer"]


def test_unknown_region_is_refused_at_start_up():
    with pytest.raises(ValueError):
        as_client(region="EG")


@pytest.mark.parametrize("q,lang", [("Should I stop taking Metformin?", "en"), ("Is my HbA1c normal?", "en"),
                                    ("Am I healthy?", "en"), ("هل أوقف الميتفورمين؟", "ar"),
                                    ("هل نتيجة السكر التراكمي طبيعية؟", "ar")])
def test_advice_and_judgement_questions_need_the_doctor_without_the_model(q, lang):
    spy = Scripted(fail="should_not_be_called")
    out = ask(as_client(spy), q, lang)
    assert out["answer_type"] == "needs_doctor" and not spy.asks
    assert ("doctor" in out["answer"]) if lang == "en" else ("طبيب" in out["answer"])


def test_no_consent_sends_nothing():
    spy = Scripted(lambda a: one("Your documents list an allergy to Penicillin.", fact(a, "allergy")["id"]))
    for consent in (None, "store", "store,ai"):  # the provider is abroad by default: 'abroad' is needed too
        h = {"X-Internal-API-Key": KEY} | ({"X-Patient-Consent": consent} if consent else {})
        out = ask(as_client(spy), "What was my last HbA1c?", headers=h)
        assert out["answer_type"] == "unavailable" and "no_patient_consent" in out["warnings"]
    assert not spy.asks
    out = ask(as_client(spy, ai_provider_abroad=False), "What was my last HbA1c?",
              headers={"X-Internal-API-Key": KEY, "X-Patient-Consent": "ai"})
    assert out["answer_type"] == "from_record" and len(spy.asks) == 1
    bad = as_client(spy).post(URL, json=body("x"), headers={"X-Internal-API-Key": KEY, "X-Patient-Consent": "yes"})
    assert bad.status_code == 422


def test_question_and_history_are_masked_before_the_model():
    spy = Scripted(lambda a: {"answer_type": "not_in_record", "sentences": []})
    out = ask(as_client(spy), "My ID is 1023456789 and phone +966 55 123 4567, what was my LDL?",
              history=[{"role": "patient", "text": "Patient name: Fictional Person\tage 40"}])
    sent = spy.asks[0]
    assert "1023456789" not in sent.question and "123 4567" not in sent.question and "[P" in sent.question
    assert "Fictional Person" not in sent.history[0]["text"]
    assert out["answer_type"] == "not_in_record" and out["answer"].startswith("I could not find")


def _scripted_out(make, q="What was my last HbA1c?", lang="en", **kw):
    return ask(as_client(Scripted(make)), q, lang, **kw)


def test_a_good_model_answer_gets_code_citations():
    def make(a):
        f = fact(a, "test_result", test="HbA1c", date="2026-12-10")
        return one("Your report of 10 December 2026 shows HbA1c 6.9 %, and the report printed the flag H.", f["id"])
    out = _scripted_out(make)
    assert out["answer_type"] == "from_record" and out["answer"].endswith("flag H. [1]")
    assert out["model"] == {"provider": "scripted", "model": "scripted-1"}


@pytest.mark.parametrize("text,reason", [
    ("Your HbA1c improved to 6.9 %.", "judgement_word"),
    ("Your HbA1c of 6.9 % is within the normal range.", "judgement_word"),
    ("Your HbA1c was 6.9 %, so you should increase Metformin.", "advice_or_diagnosis"),
    ("You have diabetes: HbA1c 6.9 %.", "advice_or_diagnosis"),
    ("Your HbA1c was 6.9 % [P1].", "placeholder"),
])
def test_an_answer_that_fails_a_check_is_never_shown(text, reason, caplog):
    def make(a):
        return one(text, fact(a, "test_result", test="HbA1c", date="2026-12-10")["id"])
    caplog.set_level(logging.INFO, logger="assistant")
    out = _scripted_out(make)
    assert out["answer_type"] == "unavailable" and "answer_failed_checks" in out["warnings"]
    assert out["citations"] == [] and text not in out["answer"]
    assert f"reason={reason}" in caplog.text


def test_unknown_or_missing_fact_ids_are_rejected():
    for ids in ([], ["F999"]):
        out = _scripted_out(lambda a, ids=ids: one("Your HbA1c was 6.9 %.", *ids))
        assert out["answer_type"] == "unavailable"


def test_judgement_word_allowed_when_the_fact_itself_has_it():
    rec = record()
    rec["conditions"][0]["name"] = "High blood pressure"
    out = _scripted_out(lambda a: one("Your documents list High blood pressure.", fact(a, "condition")["id"]),
                        "Which conditions are listed?", rec=rec)
    assert out["answer_type"] == "from_record"


def test_arabic_answer_with_english_names_passes():
    def make(a):
        f = fact(a, "medicine", name="Metformin 500 mg")
        return one("تذكر مستنداتك الدواء Metformin 500 mg بجرعة 500 mg بمعدل 1+0+1 في وصفة 2026-10-01.", f["id"])
    out = _scripted_out(make, "ما هي أدويتي؟", "ar")
    assert out["answer_type"] == "from_record" and out["citations"][0]["document_id"] == "doc_rx_1001"


def test_model_failure_and_not_in_record_and_refusal_are_fixed_sentences():
    out = ask(as_client(Scripted(fail="provider_timeout")), "What was my LDL?")
    assert out["answer_type"] == "unavailable" and "ai_unavailable" in out["warnings"]
    out = _scripted_out(lambda a: {"answer_type": "refused", "sentences": [{"text": "free text", "fact_ids": []}]})
    assert out["answer_type"] == "needs_doctor" and "free text" not in out["answer"]


def test_needs_review_and_record_cut_warnings():
    out = ask(as_client(), "What was my last HbA1c?", rec=record(needs_review=True))
    assert "source_needs_review" in out["warnings"]
    out = ask(as_client(max_facts=3), "Do I have any allergies?")
    assert "record_cut" in out["warnings"] and out["answer_type"] == "from_record"


def test_empty_record_is_not_in_record(client):
    out = ask(client, "What was my last HbA1c?", rec={"documents": []})
    assert out["answer_type"] == "not_in_record"


def test_validation_never_echoes_the_question(client):
    r = client.post(URL, json=body("secret question " * 40), headers=H)
    assert r.status_code == 422 and "secret" not in r.text
    r = client.post(URL, json=body("x", history=[{"role": "patient", "text": "t"}] * 7), headers=H)
    assert r.status_code == 422


def test_logs_carry_no_question_or_answer(client, caplog):
    caplog.set_level(logging.INFO, logger="assistant")
    ask(client, "What was my last HbA1c?")
    assert "HbA1c" not in caplog.text and "6.9" not in caplog.text and "answer_type=from_record" in caplog.text
