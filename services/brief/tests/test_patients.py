"""The 15 made-up patients: expected content (written by hand) and the automatic checks of spec section 6."""

from __future__ import annotations

import re
import unicodedata

import pytest
from brief import pdf as briefpdf
from brief.build import build_brief
from brief.errors import ServiceError
from brief.labels import CHECKS, DOC_TYPES, L
from brief.translate import mock
from brief_helpers import AS_OF_DATE, request_for
from patients import PATIENTS

OK = [p for p in PATIENTS if "error" not in p.expect]
LANGS = ("en", "ar", "both")

FORBIDDEN_EN = re.compile(r"\b(normal|abnormal|improv\w*|wors\w*|better|risk\w*|recommend\w*|should|healthy|"
                          r"danger\w*|good|bad|concern\w*|diagnos\w*)\b", re.IGNORECASE)
FORBIDDEN_AR = ["طبيعي", "غير طبيعي", "تحسن", "تحسّن", "أسوأ", "سيء", "خطر", "خطير", "ننصح", "يجب", "يُنصح", "جيد",
                "تشخيص"]


def _brief(p, **opt):
    return build_brief(request_for(p, **opt), as_of=AS_OF_DATE, translate=mock)


def _layer0(p):
    return {d["document_id"]: d["extraction"] for d in p.documents}


# ---------------- expected content, written by hand ----------------


@pytest.mark.parametrize("p", OK, ids=lambda p: p.pid)
def test_expected_content(p):
    c = _brief(p)
    e = p.expect
    p1 = c.page1
    if "tests" in e:
        got = [(r.name, r.value, r.date, r.previous_value, r.previous_date, r.difference, r.days) for r in p1.tests]
        assert got == e["tests"]
    if "tests_names" in e:
        assert [r.name for r in p1.tests] == e["tests_names"]
    if "tests_count" in e:
        assert len(p1.tests) == e["tests_count"]
    if "more_tests" in e:
        assert p1.more_tests == e["more_tests"]
    if "confirmed" in e:
        assert [m.name for m in p1.confirmed_medications] == e["confirmed"]
    if "unconfirmed" in e:
        assert [m.name for m in p1.unconfirmed_medications] == e["unconfirmed"]
    if "vitals" in e:
        assert [(v.name, v.value) for v in p1.vitals] == e["vitals"]
    if "vital_names" in e:
        assert [v.name for v in p1.vitals] == e["vital_names"]
    if "vitals_count" in e:
        assert len(p1.vitals) == e["vitals_count"]
    for name, (latest, prev) in e.get("vital_prev", {}).items():
        row = next(v for v in p1.vitals if v.name == name)
        assert (row.value, row.previous_value) == (latest, prev)
    if "checks" in e:
        assert [ch.code for ch in c.appendix.checks] == e["checks"]
    if "translations" in e:
        assert sum(1 for x in c.patient_text if x.translation) == e["translations"]
    if "visits" in e:
        assert [v.date for v in c.appendix.visits] == e["visits"]
    if "appendix_tests" in e:
        assert len(c.appendix.tests) == e["appendix_tests"]
    for n, of in e.get("duplicate_of", {}).items():
        assert c.appendix.documents[int(n) - 1].duplicate_of == of
    if e.get("identity"):
        assert c.name and c.age
    else:
        assert c.name is None and c.age is None
    if "hide" in e:
        assert all(t.name != e["hide"] for t in c.appendix.tests)


def test_empty_record_is_refused():
    p = next(p for p in PATIENTS if p.expect.get("error"))
    with pytest.raises(ServiceError) as ei:
        _brief(p)
    assert ei.value.error_code == "nothing_to_show"


# ---------------- every fact traces to its source document ----------------


@pytest.mark.parametrize("p", OK, ids=lambda p: p.pid)
def test_every_fact_matches_its_source(p):
    c = _brief(p)
    src = _layer0(p)
    docs = {d.n: d.document_id for d in c.appendix.documents}

    def sources(ns):
        assert ns, "a fact without a source"
        return [src[docs[n]] for n in ns]

    for r in c.page1.tests:
        found = [x for e in sources(r.sources) for x in e["labs"]
                 if x["value"] == r.value and (x.get("reference_range") == r.reference_range)
                 and (x.get("flag") == r.flag)]
        assert found, (r.name, r.value)
        assert all(e["report_date"] == r.date for e in sources(r.sources))
    for t in c.appendix.tests:
        for cell in t.results:
            if cell.sources:
                assert any(x["value"] == cell.value for e in sources(cell.sources) for x in e["labs"])
    for m in c.page1.confirmed_medications + c.page1.unconfirmed_medications + c.appendix.medications:
        assert any(x["name"] == m.name and x.get("dosage") == m.dosage and x.get("frequency") == m.frequency
                   for e in sources(m.sources) for x in e["medications"]), m.name
    for v in c.page1.vitals + c.appendix.vitals:
        assert any(x["value"] == v.value and x["measured_at"] == v.date for e in sources(v.sources)
                   for x in e["vitals"]), v.name


# ---------------- no interpretation words in anything the code writes ----------------


def _fixed_texts() -> list[str]:
    out = [x for pair in L.values() for x in pair] + [x for pair in CHECKS.values() for x in pair]
    return out + [x for pair in DOC_TYPES.values() for x in pair]


def test_fixed_wording_has_no_interpretation_words():
    for s in _fixed_texts():
        assert not FORBIDDEN_EN.search(s), s
        assert not any(w in s for w in FORBIDDEN_AR), s


@pytest.mark.parametrize("p", OK, ids=lambda p: p.pid)
def test_generated_lines_have_no_interpretation_words(p):
    for ch in _brief(p).appendix.checks:
        assert not FORBIDDEN_EN.search(ch.en) and not any(w in ch.ar for w in FORBIDDEN_AR)


# ---------------- PDF: page 1 fits, Arabic renders, same input same output ----------------


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("p", OK, ids=lambda p: p.pid)
def test_page1_fits_one_page(p, lang):
    pdf, pages, placed = briefpdf.render(_brief(p, language=lang))
    ctx = briefpdf.Ctx(lang)
    assert briefpdf._count_pages(briefpdf.page1(ctx, placed), ctx) == 1
    assert pdf.startswith(b"%PDF") and pages >= 2


def _fonts() -> list[tuple[str, str]]:
    """The default font, and DejaVu Sans (the Linux / Docker font, wider than Arial) wherever it is found."""
    from pathlib import Path
    out = [("", "")]
    dirs = [Path("/usr/share/fonts/truetype/dejavu")]
    try:
        import matplotlib
        dirs.append(Path(matplotlib.get_data_path()) / "fonts" / "ttf")
    except ImportError:
        pass
    for d in dirs:
        if (d / "DejaVuSans.ttf").is_file() and (d / "DejaVuSans-Bold.ttf").is_file():
            out.append((str(d / "DejaVuSans.ttf"), str(d / "DejaVuSans-Bold.ttf")))
            break
    return out


@pytest.mark.parametrize("font", _fonts(), ids=lambda f: "dejavu" if f[0] else "default")
@pytest.mark.parametrize("lang", LANGS)
def test_page1_fits_with_the_longest_text_and_translation(font, lang):
    """Every patient field at its maximum length, translated to the same length: page 1 still fits."""
    p = next(p for p in PATIENTS if p.pid == "p15_long_text")
    ar, en = "ب" * 6 + " " + "ت" * 5 + " ", "words " * 2
    longest = {"reason": (ar * 50)[:500], "symptoms": (ar * 50)[:500], "questions": [(ar * 20)[:200]] * 5,
               "allergies": (ar * 30)[:300], "conditions": (ar * 30)[:300]}
    req = request_for(p, language=lang)
    req.patient = req.patient.model_copy(update=longest)

    def same_length(text: str, target: str) -> str:
        return ((en * 100) if target == "en" else (ar * 100))[:len(text)]

    c = build_brief(req, as_of=AS_OF_DATE, translate=same_length)
    _, _, placed = briefpdf.render(c, *font)
    ctx = briefpdf.Ctx(lang)
    assert briefpdf._count_pages(briefpdf.page1(ctx, placed), ctx) == 1
    assert placed.page1.checks  # at least one point to check always stays on page 1
    if not placed.page1.tests:
        assert placed.page1.more_tests == 12
    if lang != "ar":  # Arabic text in an Arabic brief is not translated
        assert placed.page1.translations_in_appendix


def test_page1_trimming_keeps_everything_in_the_appendix():
    p = next(p for p in PATIENTS if p.pid == "p15_long_text")
    c = _brief(p)
    _, _, placed = briefpdf.render(c)
    assert len(placed.page1.tests) + placed.page1.more_tests == len(c.page1.tests) + c.page1.more_tests
    assert len(placed.appendix.tests) == 12


def test_font_has_every_arabic_letter_used():
    briefpdf.register_fonts()
    from reportlab.pdfbase import pdfmetrics
    face = pdfmetrics.getFont(briefpdf.FONT).face
    cmap = face.charToGlyph
    texts = [p for pair in list(L.values()) + list(CHECKS.values()) + list(DOC_TYPES.values()) for p in pair]
    texts += [p.patient.get("reason", "") for p in PATIENTS]
    for s in texts:
        for ch in briefpdf.visual(s, True):
            if not ch.isspace() and ch not in "{}":
                assert ord(ch) in cmap, (s, ch, hex(ord(ch)))


def test_arabic_is_shaped_and_right_to_left_in_the_pdf():
    fitz = pytest.importorskip("pymupdf")
    p = next(p for p in PATIENTS if p.pid == "p02_ar_lab")
    pdf, _, _ = briefpdf.render(_brief(p))
    text = fitz.open(stream=pdf, filetype="pdf")[0].get_text()
    assert any(0xFE70 <= ord(ch) <= 0xFEFF for ch in text)  # presentation (joined) forms: shaped
    flat = unicodedata.normalize("NFKC", text)
    assert "ملخص الزيارة"[::-1] in flat or "ملخص الزيارة" in flat
    assert "مراجعة نتائج التحاليل"[::-1] in flat or "مراجعة نتائج التحاليل" in flat


@pytest.mark.parametrize("lang", LANGS)
def test_same_input_same_brief(lang):
    p = next(p for p in PATIENTS if p.pid == "p03_mixed_both")
    a, b = _brief(p, language=lang), _brief(p, language=lang)
    assert a.model_dump_json() == b.model_dump_json()
    assert briefpdf.render(a)[0] == briefpdf.render(b)[0]
