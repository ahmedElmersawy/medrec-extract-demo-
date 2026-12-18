"""Feature 3 additions (D139): the patient's date window, the one-page brief, suggested questions for the doctor
(code or model, checked by code), the preview -> approve -> final flow, and the short sections for the app.
All data is made up."""

from __future__ import annotations

import json
import re

import brief.suggest as sg
import pytest
from brief.build import build_brief
from brief.config import Settings
from brief.main import _writer, make_brief
from brief.schemas import VisitBriefRequest
from brief_helpers import AS_OF_DATE, H, brief_client, request_for
from patients import PATIENTS, Patient, doc, lab, med, vit
from test_patients import FORBIDDEN_AR, FORBIDDEN_EN, _fonts
from test_recorded import _text

URL = "/api/v1/ai/visit-brief"
W = Patient("win", [
    doc("w-1", "2026-06-01", [lab("HbA1c", "7.8", "%", "4.0-5.6", "H"), lab("LDL cholesterol", "150", "mg/dL")]),
    doc("w-2", "2026-09-01", [lab("HbA1c", "7.4", "%", "4.0-5.6")], [med("Metformin", "500 mg", "twice daily")],
        kind="prescription"),
    doc("w-3", "2026-11-20", [lab("HbA1c", "6.9", "%", "4.0-5.6", "H"), lab("TSH", "2.1", "mIU/L")],
        vitals=[vit("Weight", "82", "kg", "2026-11-20")]),
], patient={"reason": "Diabetes follow-up", "allergies": "Penicillin"})


def _req(p: Patient = W, **opt) -> VisitBriefRequest:
    return request_for(p, **{"one_page": True, "suggest_questions": True, **opt})


def _settings(**kw) -> Settings:
    return Settings(_env_file=None, internal_api_key="k", **kw)


def _make(p: Patient = W, settings: Settings | None = None, consent=frozenset(), approved=None, **opt):
    req = _req(p, **opt)
    if approved is not None:
        req = req.model_copy(update={"patient": req.patient.model_copy(update={
            "approved_suggestions": VisitBriefRequest.model_validate(
                {"record": {}, "patient": {"approved_suggestions": approved}}).patient.approved_suggestions})})
    return make_brief(req, settings or _settings(), "rid-test-0001", consent, today=AS_OF_DATE)


# ---------------- the date window ----------------


def test_last_30_days_shows_only_results_in_the_window():
    out = _make(time_window={"start_date": "2026-11-12", "end_date": "2026-12-12"}, language="en")
    assert out.time_window.label == "Last 30 days" and out.time_window.label_ar == "آخر 30 يومًا"
    assert (out.time_window.start_date, out.time_window.end_date) == ("2026-11-12", "2026-12-12")
    names = [r.name for r in out.content.page1.tests]
    assert sorted(names) == ["HbA1c", "TSH"]  # LDL (June) is outside
    hb = next(r for r in out.content.page1.tests if r.name == "HbA1c")
    assert (hb.value, hb.previous_value, hb.previous_date) == ("6.9", "7.4", "2026-09-01")
    assert [v.name for v in out.content.page1.vitals] == ["Weight"]
    assert not out.content.page1.unconfirmed_medications  # metformin last seen in September


def test_a_past_window_shows_the_result_of_that_time_not_the_latest():
    out = _make(time_window={"start_date": "2026-08-01", "end_date": "2026-09-30"}, language="en")
    hb = next(r for r in out.content.page1.tests if r.name == "HbA1c")
    assert (hb.value, hb.date, hb.previous_value) == ("7.4", "2026-09-01", "7.8")
    assert [m.name for m in out.content.page1.unconfirmed_medications] == ["Metformin"]
    assert out.content.as_of == "2026-09-30" and out.content.period_months is None
    assert out.time_window.label == "1 August 2026 – 30 September 2026"
    assert "TSH" not in [r.name for r in out.content.page1.tests] and not out.content.page1.vitals


def test_window_dates_are_checked():
    c = brief_client()
    body = _req(language="en").model_dump(mode="json")
    body["options"]["time_window"] = {"start_date": "2026-12-12", "end_date": "2026-11-12"}
    r = c.post(URL, json=body, headers=H)
    assert r.status_code == 422 and r.json()["error_code"] == "validation_error"


def test_months_still_work_without_a_window():
    out = _make(language="en")
    assert out.time_window.label == "12 months" and out.content.period_months == 12


def test_ar_en_means_both_languages():
    assert _req(language="ar-en").options.language == "both"


# ---------------- one page, preview, approval ----------------


def test_default_is_one_page_preview_with_three_or_four_questions():
    r = brief_client().post(URL, json=_req().model_dump(mode="json"), headers=H)
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["page_count"] == 1 == j["pages"] and j["stage"] == "preview" and j["language"] == "both"
    assert 3 <= len(j["suggested_questions"]) <= 4
    assert all(q["source"] == "code" and q["en"] and q["ar"] for q in j["suggested_questions"])
    s = j["brief_sections"]
    assert s["allergies_and_conditions"][0] == "Allergies (patient): Penicillin"
    assert any(x.startswith("HbA1c: 6.9 % (2026-11-20; previous 7.4 % on 2026-09-01)") for x in s["recent_key_labs"])
    assert len(s["suggested_questions_for_doctor"]) == len(j["suggested_questions"])
    text = _text(__import__("base64").b64decode(j["pdf_base64"]))
    assert "PREVIEW" in text and "Do not share this copy" in text
    assert "not medical advice" in text and "Documents: [1] Lab report" in text
    assert "Appendix" not in text


def test_approved_questions_make_the_final_pdf_without_a_model_call():
    approved = [{"en": "Can we talk about my HbA1c?", "ar": "هل يمكن أن نناقش نتيجة HbA1c؟", "source": "ai"},
                {"en": "  ", "ar": None}]
    out = _make(settings=_settings(questions_provider="mock"), approved=approved)
    assert out.stage == "final" and out.content.suggestions_approved
    assert [(q.en, q.source) for q in out.suggested_questions] == [("Can we talk about my HbA1c?", "patient")]
    text = _text(__import__("base64").b64decode(out.pdf_base64))
    assert "PREVIEW" not in text and "chosen by the patient" in text and "Can we talk about my HbA1c?" in text


def test_no_suggestions_wanted_is_final_at_once():
    out = _make(suggest_questions=False)
    assert out.stage == "final" and out.suggested_questions == []


def test_approved_empty_list_removes_the_section():
    out = _make(approved=[])
    assert out.stage == "final" and not out.suggested_questions
    assert "Suggested questions" not in _text(__import__("base64").b64decode(out.pdf_base64))


@pytest.mark.parametrize("font", _fonts(), ids=lambda f: "dejavu" if f[0] else "default")
@pytest.mark.parametrize("lang", ["en", "ar", "both"])
@pytest.mark.parametrize("p", PATIENTS, ids=lambda p: p.pid)
def test_every_patient_fits_one_page_with_questions(p, lang, font):
    if not p.documents and not p.patient:
        pytest.skip("nothing to show")
    s = _settings(font_regular=font[0], font_bold=font[1])
    req = _req(p, language=lang)
    try:
        out = make_brief(req, s, "rid-test-0001", frozenset(), today=AS_OF_DATE)
    except Exception as e:  # noqa: BLE001
        assert getattr(e, "error_code", "") == "nothing_to_show"
        return
    assert out.page_count == 1, (p.pid, lang)
    if out.suggested_questions:
        assert 1 <= len(out.content.suggestions) <= 4


# ---------------- code questions ----------------


@pytest.mark.parametrize("p", PATIENTS + [W], ids=lambda p: p.pid)
def test_code_questions_use_only_brief_wording(p):
    if not p.documents:
        return
    if p.pid == "p10_empty":
        return
    c = build_brief(_req(p, language="both"), as_of=AS_OF_DATE)
    for q in sg.code_questions(c, "both"):
        assert q.en.endswith("?") and q.ar.endswith("؟")
        assert not FORBIDDEN_EN.search(q.en), q.en
        assert not any(w in q.ar for w in FORBIDDEN_AR), q.ar


def test_code_questions_start_with_the_flagged_result_and_the_change():
    c = build_brief(_req(language="en", time_window={"start_date": "2026-11-12", "end_date": "2026-12-12"}),
                    as_of=AS_OF_DATE)
    qs = [q.en for q in sg.code_questions(c, "en")]
    assert qs[0] == ('My HbA1c was 6.9 % on 20 November 2026, with the flag "H" printed by the lab. What does this '
                     "result mean for me?")
    assert len(qs) == 3 and sum("HbA1c" in q for q in qs) == 1  # one question per test; no medicine in the window


# ---------------- model questions: every one checked by code ----------------


def _content(lang="both"):
    return build_brief(_req(language=lang), as_of=AS_OF_DATE)


def test_mock_model_questions_pass_and_the_invented_number_is_dropped():
    c = _content()
    out = sg.suggest(c, sg.mock_writer)
    ai = [q for q in out if q.source == "ai"]
    assert len(ai) >= 3 and all("999" not in (q.en or "") for q in out)
    assert ai[0].about and ai[0].en.endswith("?") and ai[0].ar.endswith("؟")


@pytest.mark.parametrize("question,why", [
    ("My HbA1c is 6.9 %, which is good, right?", "judgement_word"),
    ("Is my HbA1c of 8.2 % a problem?", "number_not_in_facts"),
    ("Should I stop Metformin 500 mg?", "advice_wording"),
    ("You have diabetes, do you agree?", "advice_or_diagnosis"),
    ("My HbA1c was 6.9 %.", "not_a_question"),
    ("هل نتيجة HbA1c لدي 6.9 %؟", "wrong_language"),
])
def test_bad_model_questions_are_rejected(question, why):
    c = _content("en")
    facts = sg.facts_from(c)
    values = [v for f in facts for v in f.values]
    assert sg.check_question(question, "en", values) == why


def test_a_printed_flag_may_be_quoted():
    facts = sg.facts_from(_content("en"))
    values = [v for f in facts for v in f.values] + ["High"]
    assert sg.check_question('My HbA1c of 6.9 % was marked "High". What does that mean for me?', "en", values) is None


def test_model_questions_need_existing_facts_and_no_duplicates():
    c = _content("en")
    facts = sg.facts_from(c)
    raw = json.dumps({"questions": [
        {"en": "Can we talk about my HbA1c result?", "facts": [facts[0].id]},
        {"en": "Can we talk about my HbA1c result?", "facts": [facts[0].id]},
        {"en": "Can we talk about my TSH result?", "facts": ["F99"]},
        {"en": "Can we talk about my TSH result?", "facts": []},
        "not an object",
    ]})
    out = sg.model_questions(raw, facts, "en", own=[])
    assert [q.en for q in out] == ["Can we talk about my HbA1c result?"]
    assert sg.model_questions("not json", facts, "en", own=[]) == []
    assert sg.model_questions(None, facts, "en", own=[]) == []


def test_too_few_model_questions_are_topped_up_with_code_questions():
    c = _content("en")
    one = lambda facts, lang, n, own: json.dumps(
        {"questions": [{"en": "Can we talk about my HbA1c result?", "facts": [facts[0].id]}]})
    out = sg.suggest(c, one)
    assert [q.source for q in out][:1] == ["ai"] and len(out) >= 3 and {q.source for q in out[1:]} == {"code"}
    assert not any("HbA1c" in (q.en or "") for q in out[1:])  # the code questions do not ask about HbA1c again


def test_sensitive_records_never_go_to_the_model():
    p = Patient("sens", [doc("s-1", "2026-11-01", [lab("Beta hCG (pregnancy test)", "1200", "mIU/mL")])])
    c = build_brief(_req(p, language="en"), as_of=AS_OF_DATE)
    called = []
    out = sg.suggest(c, lambda *a: called.append(1) or None)
    assert not called and out and {q.source for q in out} == {"code"}


def test_the_model_never_sees_the_patients_name():
    p = Patient("named", W.documents, patient={"reason": "Follow-up for Sara Alqahtani, call 0551234567",
                                               "name": "Sara Alqahtani"})
    c = build_brief(_req(p, language="en", show_identity=True), as_of=AS_OF_DATE)
    seen = []
    sg.suggest(c, lambda facts, lang, n, own: seen.append(sg.prompt(facts, lang, n, own, "x")) or None)
    assert seen and "Sara" not in seen[0] and "0551234567" not in seen[0] and "[P" in seen[0]


# ---------------- when the model may run ----------------


def test_model_only_with_paid_key_and_consent():
    g = {"questions_provider": "gemini", "gemini_api_key": "x"}
    assert _writer(_settings(), frozenset({"ai", "abroad"}), "p") is None  # code by default
    assert _writer(_settings(**g), frozenset({"ai", "abroad"}), "p") is None  # no paid key confirmed
    assert _writer(_settings(**g, translate_paid_key=True), frozenset({"ai"}), "p") is None  # provider abroad
    assert _writer(_settings(**g, translate_paid_key=True), frozenset({"ai", "abroad"}), "p") is not None
    assert _writer(_settings(questions_provider="mock"), frozenset(), "p") is sg.mock_writer


def test_logs_carry_no_question_text(caplog):
    import logging
    caplog.set_level(logging.INFO, logger="brief")
    out = _make(settings=_settings(questions_provider="mock"))
    logged = " ".join(r.getMessage() for r in caplog.records)
    assert "suggest_source=model" in logged and "stage=preview" in logged
    for q in out.suggested_questions:
        assert (q.en or "") not in logged and "HbA1c" not in logged
    assert not re.search(r"\d+\.\d+ %", logged)
