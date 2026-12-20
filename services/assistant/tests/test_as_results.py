"""Results in answers are rows from the documents; a number that does not match its document is never shown."""

from __future__ import annotations

import json
import logging

import pytest
from as_helpers import H, Scripted, as_client, body, fact


def _ask(make, q="What are my latest results?", lang="en"):
    return as_client(Scripted(make)).post("/api/v1/ai/chat", headers=H, json=body(q, lang)).json()


def _hba1c(a):
    return fact(a, "test_result", test="HbA1c", date="2026-12-10")


def _ref(f, **kw):
    return {"fact_id": f["id"], "test": f["test"], "value": f["value"], "unit": f.get("unit"), **kw}


def _rows(out):
    return [r for b in out["blocks"] if b["kind"] == "results" for r in b["results"]]


@pytest.fixture
def logs(caplog):
    caplog.set_level(logging.INFO, logger="assistant")
    return caplog


def test_listed_results_become_rows_from_the_document(logs):
    def make(a):
        h, ldl = _hba1c(a), fact(a, "test_result", test="LDL cholesterol")
        return {"answer_type": "from_record", "results": [_ref(h), _ref(ldl)], "sentences": [
            {"text": "Here are your latest results.", "fact_ids": [h["id"], ldl["id"]]},
            {"text": "Your report of 10 December 2026 shows HbA1c 6.9 %.", "fact_ids": [h["id"]]},
            {"text": "Your report of 14 September 2026 shows LDL cholesterol 3.4 mmol/L.", "fact_ids": [ldl["id"]]}]}
    out = _ask(make)
    assert [b["kind"] for b in out["blocks"]] == ["text", "results"]
    rows = _rows(out)
    assert [(r["test"], r["value"], r["unit"], r["printed_flag"], r["checked"]) for r in rows] == [
        ("HbA1c", "6.9", "%", "H", "matched"), ("LDL cholesterol", "3.4", "mmol/L", None, "matched")]
    assert rows[0]["document_id"] == "doc_lab_1210" and rows[0]["page"] == 2
    assert rows[1]["document_id"] == "doc_lab_0914" and rows[1]["page"] == 1
    assert {c["n"] for c in out["citations"]} == {r["citation"] for r in rows}
    assert "value_mismatch" not in logs.text and "value_corrected" not in out["warnings"]


def test_a_wrong_listed_value_shows_the_documents_value_and_is_logged(logs):
    def make(a):
        h = _hba1c(a)
        return {"answer_type": "from_record", "results": [_ref(h, value="6.5")], "sentences": [
            {"text": "Your report of 10 December 2026 shows HbA1c 6.9 %.", "fact_ids": [h["id"]]}]}
    out = _ask(make)
    assert _rows(out)[0]["value"] == "6.9" and _rows(out)[0]["checked"] == "corrected"
    assert "6.5" not in json.dumps(out) and "value_corrected" in out["warnings"]
    assert "event=value_mismatch" in logs.text and "reason=value_differs fact_kind=test_result" in logs.text


@pytest.mark.parametrize("field,value,reason", [("unit", "mmol/mol", "unit_differs"),
                                               ("test", "LDL Cholesterol", "test_differs")])
def test_a_wrong_unit_or_test_name_is_logged(field, value, reason, logs):
    def make(a):
        h = _hba1c(a)
        return {"answer_type": "from_record", "results": [_ref(h, **{field: value})], "sentences": [
            {"text": "Your report of 10 December 2026 shows HbA1c 6.9 %.", "fact_ids": [h["id"]]}]}
    out = _ask(make)
    assert _rows(out)[0]["checked"] == "corrected" and f"reason={reason}" in logs.text


def test_a_result_sentence_with_a_wrong_number_is_replaced_by_the_document(logs):
    def make(a):
        return {"answer_type": "from_record", "results": [], "sentences": [
            {"text": "Your HbA1c was 6.5 % on 10 December 2026.", "fact_ids": [_hba1c(a)["id"]]}]}
    out = _ask(make)
    assert out["answer_type"] == "from_record"
    assert _rows(out)[0]["value"] == "6.9" and _rows(out)[0]["checked"] == "corrected"
    assert "6.5" not in json.dumps(out)
    assert "reason=sentence_number fact_kind=test_result" in logs.text


def test_another_wrong_number_becomes_could_not_confirm_with_its_source(logs):
    def make(a):
        m = fact(a, "medicine", name="Metformin 500 mg")
        al = fact(a, "allergy")
        return {"answer_type": "from_record", "results": [], "sentences": [
            {"text": "Your documents list an allergy to Penicillin.", "fact_ids": [al["id"]]},
            {"text": "Metformin is listed at 850 mg twice a day.", "fact_ids": [m["id"]]}]}
    out = _ask(make, "What medicines and allergies do I have?")
    assert [b["kind"] for b in out["blocks"]] == ["text", "unconfirmed"]
    note = out["blocks"][1]
    assert note["text"] == "Medora couldn't confirm this value — open the document."
    cited = {c["n"]: c["document_id"] for c in out["citations"]}
    assert [cited[n] for n in note["citations"]] == ["doc_rx_1001"]
    assert "850" not in json.dumps(out)
    assert "reason=sentence_number fact_kind=medicine" in logs.text


def test_arabic_could_not_confirm():
    def make(a):
        m = fact(a, "medicine", name="Metformin 500 mg")
        return {"answer_type": "from_record", "results": [], "sentences": [
            {"text": "الدواء Metformin مذكور بجرعة 850 mg.", "fact_ids": [m["id"]]}]}
    out = _ask(make, "ما أدويتي؟", "ar")
    assert out["blocks"][0]["text"] == "لم يتمكن ميدورا من التأكد من هذه القيمة — افتح المستند."


def test_a_listed_result_that_no_sentence_states_is_still_a_row():
    def make(a):
        h, ldl = _hba1c(a), fact(a, "test_result", test="LDL cholesterol")
        return {"answer_type": "from_record", "results": [_ref(h), _ref(ldl)], "sentences": [
            {"text": "Your report of 10 December 2026 shows HbA1c 6.9 %.", "fact_ids": [h["id"]]}]}
    assert [r["test"] for r in _rows(_ask(make))] == ["HbA1c", "LDL cholesterol"]


def test_a_listed_fact_that_is_not_a_result_or_does_not_exist_is_logged(logs):
    def make(a):
        h, al = _hba1c(a), fact(a, "allergy")
        return {"answer_type": "from_record", "results": [
            {"fact_id": "F999", "test": "HbA1c", "value": "6.9", "unit": "%"},
            {"fact_id": al["id"], "test": "Penicillin", "value": "1", "unit": None}], "sentences": [
            {"text": "Your report of 10 December 2026 shows HbA1c 6.9 %.", "fact_ids": [h["id"]]}]}
    out = _ask(make)
    assert [r["test"] for r in _rows(out)] == ["HbA1c"] and _rows(out)[0]["checked"] == "not_listed"
    assert "reason=unknown_fact fact_kind=none" in logs.text and "reason=not_a_result fact_kind=allergy" in logs.text


def test_other_failed_checks_still_reject_the_whole_answer():
    def make(a):
        h = _hba1c(a)
        return {"answer_type": "from_record", "results": [_ref(h)], "sentences": [
            {"text": "Your HbA1c was 6.5 %, so you should increase Metformin.", "fact_ids": [h["id"]]}]}
    out = _ask(make)
    assert out["answer_type"] == "unavailable" and out["blocks"] == [] and "6.5" not in out["answer"]


def test_mismatch_logs_carry_no_value_or_name(logs):
    def make(a):
        h = _hba1c(a)
        return {"answer_type": "from_record", "results": [_ref(h, value="6.5", test="HbA1c")], "sentences": [
            {"text": "Your HbA1c was 7.7 % on 10 December 2026.", "fact_ids": [h["id"]]}]}
    _ask(make)
    lines = [r.getMessage() for r in logs.records if "value_mismatch" in r.getMessage()]
    assert len(lines) == 2
    assert not any(x in " ".join(lines) for x in ("6.5", "7.7", "6.9", "HbA1c", "%"))


def test_an_old_style_answer_without_results_still_parses():
    def make(a):
        return {"answer_type": "from_record", "sentences": [
            {"text": "Your documents list an allergy to Penicillin.", "fact_ids": [fact(a, "allergy")["id"]]}]}
    out = _ask(make, "What am I allergic to?")
    assert out["answer"] == "Your documents list an allergy to Penicillin. [1]"
    assert out["blocks"] == [{"kind": "text", "text": out["answer"], "results": [], "citations": []}]
