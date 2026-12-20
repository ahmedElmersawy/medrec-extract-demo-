"""D145: the brief's results tables use the app's plain test names (with the printed name kept) and add an arrow
and words next to a printed H or L flag, from the flag only. All data is made up."""

from __future__ import annotations

import unicodedata

import pymupdf
import pytest
from brief.build import build_brief
from brief.pdf import render
from brief.test_names import flag_direction, plain_name
from brief_helpers import AS_OF_DATE, request_for
from patients import Patient, doc, lab

P = Patient("names", [
    doc("n-a", "2026-09-14", [lab("Ferritin", "702", "ng/mL", "13 - 150", "H"), lab("Hemoglobin", "8.8", "g/dL", "12.0 - 15.5", "L"),
                               lab("Zinc", "80", "ug/dL", "60 - 120")]),
    doc("n-b", "2026-12-01", [lab("Ferritin", "610", "ng/mL", "13 - 150", "H"), lab("Hemoglobin", "9.6", "g/dL", "12.0 - 15.5", "L"),
                               lab("Zinc", "130", "ug/dL", "60 - 120", "A")]),
], patient={"reason": "Follow-up"})


def _text(pdf: bytes) -> str:
    with pymupdf.open(stream=pdf, filetype="pdf") as d:
        # Arabic is drawn in presentation forms: NFKC folds them back to ordinary letters
        return unicodedata.normalize("NFKC", " ".join(" ".join(p.get_text() for p in d).split()))


@pytest.mark.parametrize("printed,en,ar", [
    ("Ferritin", "Ferritin (iron store)", "مخزون الحديد (الفيريتين)"),
    ("Hemoglobin", "Haemoglobin", "الهيموغلوبين"),
    ("HbA1c", "HbA1c (3-month sugar)", "السكر التراكمي"),
    ("Reticulocyte count", "Young red cells", "الخلايا الشبكية"),
])
def test_plain_names_are_the_apps(printed, en, ar):
    assert plain_name(printed) == (en, ar)


def test_unknown_tests_keep_the_printed_name():
    assert plain_name("Zinc") is None and plain_name("") is None


@pytest.mark.parametrize("flag,direction", [("H", "above"), ("HH", "above"), ("High", "above"), ("+", "above"),
                                            ("L", "below"), ("LL", "below"), ("low", "below"), ("-", "below"),
                                            ("A", None), ("*", None), ("", None), (None, None)])
def test_direction_comes_from_the_printed_flag_only(flag, direction):
    assert flag_direction(flag) == direction


def test_english_page():
    text = _text(render(build_brief(request_for(P, language="en"), as_of=AS_OF_DATE))[0])
    assert "Ferritin (iron store) Ferritin" in text and "Haemoglobin Hemoglobin" in text  # printed name kept
    assert "H ↑ Above the lab's range" in text and "L ↓ Below the lab's range" in text
    assert "Zinc" in text and "A ↑" not in text and "A ↓" not in text  # an unreadable flag gets no words
    assert "Values copied as printed" in text


def test_arabic_page():
    text = _text(render(build_brief(request_for(P, language="ar"), as_of=AS_OF_DATE))[0])
    for word in ("الفيريتين", "الهيموغلوبين", "Ferritin", "Hemoglobin", "أعلى من معدل المختبر", "أقل من معدل المختبر"):
        assert word in text
    assert "↑" in text and "↓" in text
