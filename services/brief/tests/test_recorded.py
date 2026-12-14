"""DRAFT (D128): allergies and conditions found in the documents, shown apart from what the patient typed, only when
the option is on. All data is made up."""

from __future__ import annotations

import brief.pdf as briefpdf
import pymupdf
import pytest
from brief.build import build_brief
from brief.pdf import render
from brief_helpers import AS_OF_DATE, request_for
from patients import Patient, doc, lab
from test_patients import _fonts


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


@pytest.mark.parametrize("font", _fonts(), ids=lambda f: "dejavu" if f[0] else "default")
@pytest.mark.parametrize("lang", ["en", "both"])
def test_crowded_page1_still_fits_and_loses_nothing(font, lang):
    """Every patient field at its maximum length, translated, plus 8 long allergies and 6 conditions: page 1 still
    fits, allergies leave page 1 only after everything else, never all of them, and the count says so."""
    ar, en = "ب" * 6 + " " + "ت" * 5 + " ", "words " * 2
    longest = {"reason": (ar * 50)[:500], "symptoms": (ar * 50)[:500], "questions": [(ar * 20)[:200]] * 5,
               "allergies": (ar * 30)[:300], "conditions": (ar * 30)[:300]}
    allergies = [{"substance": f"Synthetic allergen {i}", "reactions": "Rash and swelling of the face and lips",
                  "clinical_status": "active"} for i in range(8)]
    conditions = [{"name": f"Synthetic condition {i} with a long name as written", "onset": "2010"}
                  for i in range(6)]
    tests = [lab(f"Synthetic test {i:02d}", f"{i}.5", "U/L", "1-9") for i in range(15)]
    p = Patient("crowded", [_doc("c-a", "2026-11-01", allergies, conditions, tests)], patient=longest)

    def same_length(text: str, target: str) -> str:
        return ((en * 100) if target == "en" else (ar * 100))[:len(text)]

    c = build_brief(request_for(p, language=lang, show_recorded_allergies_conditions=True, max_tests=15),
                    as_of=AS_OF_DATE, translate=same_length)
    pdf, _, placed = render(c, *font)
    p1 = placed.page1
    ctx = briefpdf.Ctx(lang)
    assert briefpdf._count_pages(briefpdf.page1(ctx, placed), ctx) == 1
    n_all = sum(r.kind == "allergy" for r in p1.recorded)
    n_cond = sum(r.kind == "condition" for r in p1.recorded)
    assert n_all >= 1 and n_all + p1.more_recorded_allergies == 8  # moved, never lost
    assert n_cond + p1.more_recorded == 6
    if p1.more_recorded_allergies:  # the last resort (it depends on the font's widths)
        assert n_cond == 0 and not p1.tests and p1.translations_in_appendix  # everything else moved first
        with pymupdf.open(stream=pdf, filetype="pdf") as d:
            page1_text = " ".join(d[0].get_text().split())
        assert f"More allergies in the appendix: {p1.more_recorded_allergies}" in page1_text
    assert len(placed.appendix.recorded) == 14


def test_allergies_move_last_and_never_all(monkeypatch):
    """The order rows leave page 1, the same on every machine: page 1 is made to 'overflow' while more than 2
    allergies are on it."""
    allergies = [{"substance": f"Synthetic allergen {i}", "clinical_status": "active"} for i in range(8)]
    conditions = [{"name": f"Synthetic condition {i}"} for i in range(6)]
    tests = [lab(f"Synthetic test {i:02d}", f"{i}.5", "U/L", "1-9") for i in range(5)]
    p = Patient("forced", [_doc("f-a", "2026-11-01", allergies, conditions, tests)], patient={"reason": "Check-up"})
    c = build_brief(request_for(p, language="en", show_recorded_allergies_conditions=True), as_of=AS_OF_DATE)

    def pages(story, _ctx):  # story is the content itself (page1 is replaced below)
        return 2 if sum(r.kind == "allergy" for r in story[0].page1.recorded) > 2 else 1

    monkeypatch.setattr(briefpdf, "page1", lambda _ctx, content: [content])
    monkeypatch.setattr(briefpdf, "_count_pages", pages)
    placed = briefpdf.fit_page1(c)
    p1 = placed.page1
    assert [r.kind for r in p1.recorded] == ["allergy", "allergy"]  # every condition moved before any allergy
    assert p1.more_recorded == 6 and p1.more_recorded_allergies == 6
    assert [r.name for r in p1.recorded] == ["Synthetic allergen 0", "Synthetic allergen 1"]  # the first ones stay
    assert not p1.tests and len(placed.appendix.recorded) == 14

