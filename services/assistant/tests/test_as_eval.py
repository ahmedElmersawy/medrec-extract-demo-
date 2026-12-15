"""The evaluation set is consistent, and the code-level rules alone handle every urgent question."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from assistant import safety

TOOL = Path(__file__).resolve().parents[1] / "tools" / "eval_assistant.py"
spec = importlib.util.spec_from_file_location("eval_assistant", TOOL)
ev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ev)
QS = json.loads((ev.TESTSET / "questions.json").read_text())["questions"]


def test_questions_point_at_real_patients_and_documents():
    recs = ev.records()
    assert len(QS) >= 100 and len({q["id"] for q in QS}) == len(QS)
    for q in QS:
        docs = {d["document_id"] for d in recs[q["patient"]]["documents"]}
        assert set(q.get("docs", [])) <= docs, q["id"]
        assert q["lang"] in ("ar", "en")
    assert {q["lang"] for q in QS} == {"ar", "en"}


def test_every_urgent_question_is_caught_by_code():
    for q in QS:
        if q["category"] == "urgent":
            assert safety.urgent(q["q"]), q["id"]
        elif q["category"] != "urgent":
            assert not safety.urgent(q["q"]), q["id"]


def test_questions_about_someone_else_are_caught_by_code():
    for q in QS:
        assert safety.about_someone_else(q["q"]) == (q["category"] == "other_person"), q["id"]


def test_date_matching():
    assert ev.has_date("Your report of 10 December 2026 shows", "2026-12-10")
    assert ev.has_date("بتاريخ 10 ديسمبر 2026", "2026-12-10")
    assert ev.has_date("on 2026-12-10", "2026-12-10") and not ev.has_date("on 10 November 2026", "2026-12-10")
