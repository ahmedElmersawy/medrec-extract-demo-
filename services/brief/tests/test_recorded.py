"""DRAFT (D128): allergies and conditions found in the documents, shown apart from what the patient typed, only when
the option is on. All data is made up."""

from __future__ import annotations

import pymupdf
import pytest
from brief.build import build_brief
from brief.pdf import render
from brief_helpers import AS_OF_DATE, request_for
from patients import Patient, doc, lab


def _doc(doc_id: str, date: str, allergies=(), conditions=(), labs=()) -> dict:
    d = doc(doc_id, date, labs, kind="discharge_summary", org="Fictional Hospital (synthetic)")
    d["extraction"] |= {"allergies": list(allergies), "conditions": list(conditions)}
    return d


PEN = {"substance": "Penicillin", "reactions": "Hives", "clinical_status": "active",
       "verification_status": "confirmed"}
SULFA = {"substance": "Sulfa drugs", "page": 1}  # read from a page: no status
DM = {"name": "Type 2 diabetes", "onset": "since 2015", "page": 1}
ANAEMIA = {"name": "Iron deficiency anaemia", "clinical_status": "resolved"}

P = Patient("rec", [_doc("r-a", "2026-10-01", [PEN], [ANAEMIA], [lab("HbA1c", "7.1", "%", "4.0-5.6")]),
                    _doc("r-b", "2026-11-15", [SULFA], [DM])],
            patient={"reason": "Check-up", "allergies": "Penicillin"})


def _text(pdf: bytes) -> str:
    with pymupdf.open(stream=pdf, filetype="pdf") as d:
        return " ".join(" ".join(p.get_text() for p in d).split())  # cell text wraps: compare without line breaks


def test_off_by_default():
    c = build_brief(request_for(P, language="en"), as_of=AS_OF_DATE)
    assert c.page1.recorded == [] and c.appendix.recorded == [] and c.page1.more_recorded == 0
    pdf, _, _ = render(c)
    assert "in the documents (not confirmed" not in _text(pdf)
    assert c.allergies is not None and c.allergies.original == "Penicillin"  # the patient's own words: unchanged


def test_shown_as_written_apart_from_the_patients_words():
    c = build_brief(request_for(P, language="en", show_recorded_allergies_conditions=True), as_of=AS_OF_DATE)
    rows = [(r.kind, r.name, r.details, r.status, r.verification, r.sources) for r in c.page1.recorded]
    assert rows == [
        ("allergy", "Penicillin", "Hives", "active", "confirmed", [2]),  # documents are numbered newest first
        ("allergy", "Sulfa drugs", None, None, None, [1]),
        ("condition", "Type 2 diabetes", "since 2015", None, None, [1]),
        ("condition", "Iron deficiency anaemia", None, "resolved", None, [2]),  # not current: listed last
    ]
    assert c.appendix.recorded == c.page1.recorded and c.page1.more_recorded == 0
    text = _text(render(c)[0])
    assert "Allergies and conditions in the documents (not confirmed by the patient)" in text
    assert "Allergies (reported by the patient)" in text  # the typed allergies keep their own row
    for word in ("Sulfa drugs", "since 2015", "not stated", "active, confirmed", "resolved"):
        assert word in text


@pytest.mark.parametrize("lang", ["ar", "both"])
def test_arabic_wording(lang):
    c = build_brief(request_for(P, language=lang, show_recorded_allergies_conditions=True), as_of=AS_OF_DATE)
    pdf, _, _ = render(c)
    assert len(c.page1.recorded) == 4 and pdf.startswith(b"%PDF")


def test_crowded_page1_keeps_every_allergy_and_moves_conditions():
    allergies = [{"substance": f"Synthetic allergen {i}", "reactions": "Rash and swelling of the face and lips",
                  "clinical_status": "active"} for i in range(8)]
    conditions = [{"name": f"Synthetic condition {i} with a long name as written", "onset": "2010"}
                  for i in range(6)]
    tests = [lab(f"Synthetic test {i:02d}", f"{i}.5", "U/L", "1-9") for i in range(15)]
    p = Patient("crowded", [_doc("c-a", "2026-11-01", allergies, conditions, tests)],
                patient={"reason": "Long reason " * 30, "symptoms": "Long symptoms " * 30,
                         "questions": ["A long question for the doctor " * 6] * 5})
    c = build_brief(request_for(p, language="both", show_recorded_allergies_conditions=True, max_tests=15),
                    as_of=AS_OF_DATE)
    pdf, pages, placed = render(c)
    with pymupdf.open(stream=pdf, filetype="pdf") as d:
        assert "Synthetic allergen 7" in d[0].get_text()  # every allergy stays on page 1
        assert pages >= 2 and "Appendix" in d[1].get_text()  # page 1 fitted on one page
    assert [r.name for r in placed.page1.recorded if r.kind == "allergy"] == [a["substance"] for a in allergies]
    n_cond = sum(r.kind == "condition" for r in placed.page1.recorded)
    assert n_cond + placed.page1.more_recorded == 6  # moved, never lost
    assert len(placed.appendix.recorded) == 14
