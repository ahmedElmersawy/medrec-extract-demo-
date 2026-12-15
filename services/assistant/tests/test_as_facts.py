"""The record as numbered facts: every fact keeps its documents and pages; the limit keeps the useful ones."""

from __future__ import annotations

from as_helpers import record
from assistant.facts import build_facts
from assistant.schemas import InRecord


def test_every_kind_becomes_facts_with_documents_and_pages():
    facts, cut = build_facts(InRecord.model_validate(record()), 400)
    assert not cut
    kinds = [f.data["kind"] for f in facts]
    assert {"allergy", "condition", "medicine", "document", "test_result", "test_change", "vital"} <= set(kinds)
    assert [f.id for f in facts] == [f"F{i}" for i in range(1, len(facts) + 1)]
    hba = [f for f in facts if f.data["kind"] == "test_result" and f.data["test"] == "HbA1c"]
    assert [f.data["date"] for f in hba] == ["2026-12-10", "2026-09-14"]  # newest first
    assert hba[0].pages == {"doc_lab_1210": 2} and hba[0].data["printed_flag"] == "H"
    change = next(f for f in facts if f.data["kind"] == "test_change")
    assert set(change.document_ids) == {"doc_lab_0914", "doc_lab_1210"} and change.data["difference"] == "-0.9"
    assert all(None not in f.data.values() for f in facts)


def test_limit_keeps_allergies_conditions_and_medicines_first():
    facts, cut = build_facts(InRecord.model_validate(record()), 4)
    assert cut and [f.data["kind"] for f in facts] == ["allergy", "condition", "medicine", "medicine"]
