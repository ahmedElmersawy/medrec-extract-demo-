"""POST /api/v1/ai/record-summary: code chooses the facts, the model only words them, every sentence is checked,
and any failure gives the summary written by code. Every patient and document here is made up."""

from __future__ import annotations

import json
import logging

from as_helpers import KEY, H, Scripted, as_client, as_settings, record
from assistant.facts import SUMMARY_LIMITS, summary_facts
from assistant.llm.anthropic import AnthropicAnswerer
from assistant.llm.base import Ask
from assistant.llm.prompt import STRICT_RULES, SUMMARY_PROMPT, SYSTEM_PROMPT, prompt_for
from assistant.schemas import InRecord
from assistant.summary import day
from test_as_adapters import GOOD, _anthropic

URL = "/api/v1/ai/record-summary"


def post(client, language="en", rec=None, headers=None):
    r = client.post(URL, headers=headers or H, json={"language": language, "record": rec or record()})
    assert r.status_code == 200, r.text
    return r.json()


def by_kind(ask: Ask) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for f in ask.facts:
        out.setdefault(f["kind"], []).append(f["id"])
    return out


def good_summary(ask: Ask) -> dict:
    """A correct wording, written vitals first to show that code puts the sections in order."""
    k = by_kind(ask)
    f = {x["id"]: x for x in ask.facts}
    sent = [{"text": f"Your {f[k['vital'][0]]['name']} was 132 mmHg on 10 February 2026.", "fact_ids": k["vital"]},
            {"text": "Your documents list an allergy to Penicillin.", "fact_ids": k["allergy"]},
            {"text": "Your documents list Type 2 diabetes mellitus.", "fact_ids": k["condition"]},
            {"text": "Your documents list Atorvastatin 20 mg once daily and Metformin 500 mg 1+0+1.",
             "fact_ids": k["medicine"]},
            {"text": "Your HbA1c was 7.8 % on 14 September 2026 and 6.9 % on 10 December 2026; the report printed "
                     "the flag H.", "fact_ids": [*k["test_change"], k["test_result"][0]]},
            {"text": "Your LDL Cholesterol was 3.4 mmol/L on 14 September 2026.", "fact_ids": [k["test_result"][1]]}]
    return {"answer_type": "from_record", "sentences": sent}


def test_facts_are_chosen_by_code():
    facts, cut = summary_facts(InRecord.model_validate(record()))
    kinds = [f.data["kind"] for f in facts]
    assert kinds == ["allergy", "condition", "medicine", "medicine", "test_result", "test_change", "test_result",
                     "vital"] and not cut
    hba1c = [f.data for f in facts if f.data.get("test") == "HbA1c"]
    assert hba1c[0]["value"] == "6.9" and hba1c[1]["from_value"] == "7.8"  # latest result only, plus the change
    change = next(f for f in facts if f.data["kind"] == "test_change")
    assert change.pages == {"doc_lab_0914": 1, "doc_lab_1210": 2}


def test_ai_summary_in_sections_with_citations():
    s = Scripted(good_summary)
    j = post(as_client(s))
    assert j["summary_type"] == "ai" and j["model"] == {"provider": "scripted", "model": "scripted-1"}
    assert [x["kind"] for x in j["sections"]] == ["overview", "allergies", "conditions", "medicines", "tests",
                                                  "vitals"]
    assert j["sections"][0]["sentences"][0]["text"] == (
        "Your record has 4 documents, from 10 February 2026 to 10 December 2026.")
    assert j["sections"][0]["title"] == "Your record" and j["sections"][4]["title"] == "Latest test results"
    # citation numbers follow the reading order, one per document and page
    assert [(c["n"], c["document_id"], c["page"]) for c in j["citations"]] == [
        (1, "doc_sum_0210", 3), (2, "doc_rx_1001", 1), (3, "doc_lab_0914", 1), (4, "doc_lab_1210", 2)]
    assert j["sections"][-1]["sentences"][0]["citations"] == [1]  # the vital reuses its document's citation
    assert "Penicillin. [1]" in j["summary"] and j["medical_disclaimer"].startswith("This summary")
    ask = s.asks[0]
    assert ask.task == "summary" and ask.question == "" and ask.history == []


def test_mock_summary_arabic():
    j = post(as_client(), "ar")
    assert j["summary_type"] == "ai" and j["sections"][0]["title"] == "سجلك"
    assert "يحتوي سجلك على 4 مستندات، من 10 فبراير 2026 إلى 10 ديسمبر 2026." in j["summary"]
    assert "10 ديسمبر 2026" in j["summary"] and j["medical_disclaimer"].startswith("يعتمد")


def test_empty_record():
    s = Scripted(good_summary)
    j = post(as_client(s), rec={"documents": []})
    assert j["summary_type"] == "empty" and j["citations"] == [] and not s.asks
    assert j["sections"][0]["sentences"][0]["text"].startswith("Your record has no documents yet")


def test_documents_without_facts_get_the_overview_only():
    j = post(as_client(Scripted(good_summary)), rec={"documents": [{"document_id": "d1", "date": "2026-05-03"}]})
    assert j["summary_type"] == "code" and [x["kind"] for x in j["sections"]] == ["overview"]
    assert j["summary"].endswith("Your record has 1 document, dated 3 May 2026.")


def test_no_consent_gives_code_summary_without_calling_the_model():
    s = Scripted(good_summary)
    j = post(as_client(s), headers={"X-Internal-API-Key": KEY, "X-Patient-Consent": "store"})
    assert j["summary_type"] == "code" and "no_patient_consent" in j["warnings"] and not s.asks
    assert j["model"] == {"provider": "code", "model": None}
    assert "Your HbA1c result was 6.9 % on 10 December 2026 (range printed on the report: 4.0 - 5.6). The report " \
           "printed the flag H." in j["summary"]
    assert "Metformin 500 mg, 1+0+1, is listed in your document of 1 October 2026." in j["summary"]
    assert len(j["citations"]) == 4


def test_provider_failure_gives_code_summary():
    j = post(as_client(Scripted(fail="provider_timeout")))
    assert j["summary_type"] == "code" and "ai_unavailable" in j["warnings"]


def _broken(change):
    def make(ask: Ask) -> dict:
        out = good_summary(ask)
        change(out["sentences"], by_kind(ask))
        return out
    return make


def test_rejected_wordings_fall_back_to_code(caplog):
    cases = {
        "fact_left_out": lambda s, k: s.pop(0),
        "mixed_sections": lambda s, k: s[1]["fact_ids"].extend(k["condition"]),
        "judgement_word": lambda s, k: s[5].update(text="Your LDL Cholesterol was high at 3.4 mmol/L."),
        "number_not_in_facts": lambda s, k: s[5].update(text="Your LDL Cholesterol was 3.9 mmol/L."),
        "advice_or_diagnosis": lambda s, k: s[2].update(text="You have Type 2 diabetes mellitus."),
        "unknown_or_missing_fact": lambda s, k: s[2].update(fact_ids=["F99"]),
    }
    for reason, change in cases.items():
        caplog.clear()
        with caplog.at_level(logging.INFO, logger="assistant"):
            j = post(as_client(Scripted(_broken(change))))
        assert j["summary_type"] == "code" and "summary_failed_checks" in j["warnings"], reason
        assert f"reason={reason}" in caplog.text, reason


def test_not_from_record_answer_falls_back():
    j = post(as_client(Scripted(lambda a: {"answer_type": "not_in_record", "sentences": []})))
    assert j["summary_type"] == "code" and "summary_failed_checks" in j["warnings"]


def test_limits_cut_with_warning():
    labs = [{"test_name": f"Fictional test {i}", "value": str(i), "unit": "U"} for i in range(1, 20)]
    rec = {"documents": [{"document_id": "d1", "date": "2026-05-03", "document_type": "laboratory_report",
                          "organization": "Fictional Lab (synthetic)"}],
           "tests": [{"name": x["test_name"], "unit": "U", "results": [{"date": "2026-05-03", "value": x["value"],
                                                                         "document_ids": ["d1"]}]} for x in labs]}
    facts, cut = summary_facts(InRecord.model_validate(rec))
    assert cut and len(facts) == SUMMARY_LIMITS["test"]
    assert "summary_cut" in post(as_client(), rec=rec)["warnings"]


def test_needs_review_and_logs_carry_no_text(caplog):
    with caplog.at_level(logging.INFO, logger="assistant"):
        j = post(as_client(Scripted(good_summary)), rec=record(needs_review=True))
    assert "source_needs_review" in j["warnings"]
    assert "event=summarized" in caplog.text and "summary_type=ai" in caplog.text
    for secret in ("Penicillin", "HbA1c", "Metformin", "6.9"):
        assert secret not in caplog.text


def test_needs_the_internal_key():
    r = as_client().post(URL, json={"language": "en", "record": record()})
    assert r.status_code == 401


def test_dates_in_words():
    assert day("2026-09-14", "en") == "14 September 2026" and day("2026-09-14", "ar") == "14 سبتمبر 2026"
    assert day("2026-09", "en") == "September 2026" and day("2026-13-01", "en") == "2026-13-01"
    assert day("12/03/2026", "en") == "12/03/2026" and day(None, "en") is None


def test_prompts_share_the_strict_rules_and_adapters_pick_by_task():
    assert SUMMARY_PROMPT.endswith(STRICT_RULES) and SYSTEM_PROMPT.endswith(STRICT_RULES)
    ask = Ask(language="en", question="", history=[], task="summary",
              facts=[{"id": "F1", "kind": "test_result", "test": "HbA1c", "value": "6.9"}])
    system, user = prompt_for(ask)
    assert system == SUMMARY_PROMPT and json.loads(user.split("\n", 1)[1]) == {"language": "en",
                                                                              "facts": ask.facts}
    client, calls = _anthropic([GOOD])
    AnthropicAnswerer(as_settings(), "k", "claude-x", client=client).answer(ask)
    assert calls[0]["system"] == SUMMARY_PROMPT and "question" not in calls[0]["messages"][0]["content"]
