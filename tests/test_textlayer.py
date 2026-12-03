"""Shared text-layer check (medrec/textlayer.py) + the data script that wraps it."""

from __future__ import annotations

import csv
import importlib.util
from dataclasses import fields

import pymupdf
import pytest

from medrec import REPO_ROOT
from medrec.textlayer import TextLayerConfig, analyze_text, classify_page
from tests import pdf_fixtures as F

AR_TEXT = "\n".join(F.AR_LINES)
EN_TEXT = "\n".join(F.EN_LINES)


def _script():
    path = REPO_ROOT / "scripts" / "datasets" / "check_text_layer.py"
    spec = importlib.util.spec_from_file_location("check_text_layer", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- analyze_text (strings)

@pytest.mark.parametrize("text,reason", [
    (EN_TEXT, "text_layer_ok"),
    (AR_TEXT, "text_layer_ok"),
    ("x" * 50, "no_text_layer"),                                   # spec: > 50 chars needed
    ("x" * 51, "text_layer_ok"),
    (EN_TEXT + " (cid:12)(cid:7)", "cid_codes"),
    (EN_TEXT + "�" * 5, "replacement_or_mojibake"),
    (EN_TEXT + " Ø§Ù„ØªØ­Ù„ÙŠÙ„", "replacement_or_mojibake"),          # UTF-8 Arabic read as cp1252
    ("-- | -- | ** // ## " * 10 + "ab", "low_letter_digit_ratio"),
    ("\n".join(F.presentation_form_lines(F.AR_LINES)), "presentation_forms"),
    ("\n".join(F.reversed_lines(F.AR_LINES)), "reversed_arabic_words"),
    ("\n".join(F.fragmented_lines(F.AR_LINES)), "fragmented_arabic_words"),
    ("\n".join(F.with_arabic_indic_digits(F.AR_LINES)), "arabic_indic_digits_in_text_layer"),
    ("\n".join(F.AR_LINES + F.AR_PROSE), "text_layer_ok"),
    ("\n".join(F.word_order_reversed_lines(F.AR_LINES + F.AR_PROSE)), "reversed_word_order"),
    ("\n".join(F.broken_ligature_lines(F.AR_LINES + F.AR_PROSE + ["إلى المختبر على الفور", "على الطبيب",
                                                                    "الإجراءات الأولى"])), "broken_arabic_ligatures"),
])
def test_analyze_text(text, reason):
    assert analyze_text(text).reason == reason


def test_clean_arabic_has_no_reversal_or_fragment_evidence():
    s = analyze_text(AR_TEXT).signals
    assert s["reversal_rev"] == 0 and s["reversal_fwd"] > 10 and s["single_letter_arabic_ratio"] == 0.0


def test_arabic_digits_rule_can_be_disabled():
    cfg = TextLayerConfig(arabic_indic_digits_route_to_vision=False)
    assert analyze_text("\n".join(F.with_arabic_indic_digits(F.AR_LINES)), cfg).ok


def test_signals_are_numbers_only():
    s = analyze_text(AR_TEXT).signals
    assert all(isinstance(v, (int, float)) for v in s.values())


def test_yaml_config_matches_dataclass():
    loaded = TextLayerConfig.load()
    assert {f.name for f in fields(TextLayerConfig)} >= set(vars(loaded))
    assert loaded.min_text_chars == 50


# ---------------------------------------------------------------- classify_page (PDFs)

PAGE_CASES = {
    "clean_en": ([("text", F.EN_LINES, "en")], "text", "text_layer_ok"),
    "clean_ar": ([("text", F.AR_PLAIN, "ar")], "text", "text_layer_ok"),
    # Mixed Arabic/number rows: PyMuPDF extracts them in VISUAL order even from a well-formed page
    # ("13.0 - 17.0" / "13.5" interleave), so they must not take the text branch (D90).
    "arabic_table_rows": ([("text", F.AR_LINES, "ar")], "vision", "reversed_word_order"),
    "reversed_ar": ([("text", F.reversed_lines(F.AR_LINES), "ar")], "vision", "reversed_arabic_words"),
    "fragmented_ar": ([("text", F.fragmented_lines(F.AR_LINES), "ar")], "vision", "fragmented_arabic_words"),
    "presentation_ar": ([("ar_shaped", F.AR_LINES)], "vision", "presentation_forms"),
    "arabic_digits": ([("text", F.with_arabic_indic_digits(F.AR_LINES), "ar")], "vision",
                      "arabic_indic_digits_in_text_layer"),
    "no_text": ([("scan",)], "vision", "no_text_layer"),
    "ocr_scan": ([("ocr_scan", F.EN_LINES)], "vision", "ocr_text_layer_on_scan"),
    "blank": ([("blank",)], "blank", "blank_page"),
}


@pytest.mark.parametrize("name", PAGE_CASES)
def test_classify_page(name):
    spec, kind, reason = PAGE_CASES[name]
    page = pymupdf.open(stream=F.build_pdf(spec), filetype="pdf")[0]
    v = classify_page(page)
    assert (v.kind, v.reason) == (kind, reason)


def test_clean_arabic_fixture_really_is_logical_text():
    page = pymupdf.open(stream=F.build_pdf([("text", F.AR_PLAIN, "ar")]), filetype="pdf")[0]
    assert "الهيموجلوبين ضمن المعدل الطبيعي" in page.get_text()


# ---------------------------------------------------------------- scripts/datasets/check_text_layer.py

@pytest.mark.parametrize("spec,verdict", [
    ([("text", F.EN_LINES, "en")], "ok"),
    ([("text", F.AR_PLAIN, "ar")], "ok"),
    ([("text", F.reversed_lines(F.AR_LINES), "ar")], "suspect_broken"),
    ([("ar_shaped", F.AR_LINES)], "suspect_broken"),
    ([("scan",)], "no_text"),
    ([("ocr_scan", F.EN_LINES)], "ocr_layer"),
    ([("text", F.EN_LINES, "en"), ("scan",), ("blank",)], "mixed"),
    ([("text", F.EN_LINES, "en"), ("blank",)], "ok"),
])
def test_script_document_verdicts(tmp_path, spec, verdict):
    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(F.build_pdf(spec))
    assert _script().check_pdf(pdf)["verdict"] == verdict


def test_script_csv_and_unreadable(tmp_path, capsys):
    good, bad = tmp_path / "good.pdf", tmp_path / "bad.pdf"
    good.write_bytes(F.build_pdf([("text", F.EN_LINES, "en"), ("scan",)]))
    bad.write_bytes(b"%PDF-1.7 not really")
    out = tmp_path / "report.csv"
    assert _script().main([str(good), str(bad), "--csv", str(out), "--pages"]) == 0
    rows = list(csv.DictReader(out.open(encoding="utf-8")))
    assert [r["level"] for r in rows] == ["document", "page", "page", "document"]
    assert rows[0]["verdict"] == "mixed" and rows[3]["verdict"] == "unreadable"
    printed = capsys.readouterr().out
    assert "Hemoglobin" not in printed  # never prints document text
