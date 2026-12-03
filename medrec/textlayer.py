"""Can a PDF page's text layer be trusted? One implementation shared by the Feature 0 ingestion
router, the part-1 A4 router and `scripts/datasets/check_text_layer.py` (D44/D45), so they always
agree on what "broken" means. Thresholds: `config/routing.yaml` -> `text_layer`.

A page is native text only if EVERY check passes; otherwise the first failing check is the reason:
  no_text_layer                      <= min_text_chars non-space characters (and not blank)
  cid_codes                          literal "(cid:NN)": glyphs without a Unicode mapping
  replacement_or_mojibake            U+FFFD / private-use / control chars, or cp1252 mojibake (Ø§, Ã©)
  low_letter_digit_ratio             mostly symbols: an encoding/font-mapping failure
  presentation_forms                 Arabic stored as shaped glyphs (U+FB50-FEFC), not letters
  reversed_arabic_words              Arabic stored in visual (reversed) order
  fragmented_arabic_words            Arabic words split into letters/fragments (e.g. Chromium output)
  reversed_word_order                words spelled forward but placed right-to-left within the line:
                                     punctuation lands BEFORE words ("،word", lines starting with "."), or,
                                     on an Arabic-majority page, mixed rows END with their Arabic label
                                     ("13.5 g/dL الهيموجلوبين") instead of starting with it
  broken_arabic_ligatures            impossible sequences from bad glyph maps: medial ى ("عىل"),
                                     alef + hamza-alef ("باإلضافة")
  arabic_indic_digits_in_text_layer  Arabic-Indic digits: a reversed run ("٢٫٥١" for "١٥٫٢") looks
                                     valid, so it cannot be verified -> vision (fail closed)
  ocr_text_layer_on_scan             text drawn over a page-sized image: a scanner's OCR layer
Non-text pages: blank_page (no text, almost no ink) is skipped; everything else goes to vision.
Signals are numbers only (never text), so they can be logged.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml

from medrec import CONFIG_DIR

GARBLED_REASONS: frozenset[str] = frozenset({
    "cid_codes", "replacement_or_mojibake", "low_letter_digit_ratio", "presentation_forms",
    "reversed_arabic_words", "fragmented_arabic_words", "reversed_word_order", "broken_arabic_ligatures",
    "arabic_indic_digits_in_text_layer",
})

_CID = re.compile(r"\(cid:\d+\)")
_GARBAGE = re.compile(r"[�-\x00-\x08\x0B\x0C\x0E-\x1F\x7F]")
_MOJIBAKE = re.compile(r"[ÃÂØÙÚÛ][\u0080-¿Œ-Ÿ‘-›]")
_AR_LETTER = re.compile(r"[ء-يٱ-ۓۺ-ۼ]")
_AR_PRES = re.compile(r"[ﭐ-﷿ﹰ-ﻼ]")
_AR_INDIC_DIGIT = re.compile(r"[٠-٩۰-۹]")
_AR_WORD = re.compile(r"[ء-ي]+")
_PUNCT_BEFORE_WORD = re.compile(r"(?:(?<=\s)|^)[.،؛:!؟](?=[\u0621-\u064A])", re.M)
_PUNCT_AFTER_WORD = re.compile(r"(?<=[\u0621-\u064A])[.،؛:!؟]")
_BAD_SEQ = re.compile(r"ى(?=[\u0621-\u064A])|ا[أإآ]")
_DIACRITICS = re.compile(r"[ـً-ٰٟ]")  # tatweel + harakat


@dataclass(frozen=True)
class TextLayerConfig:
    min_text_chars: int = 50
    min_letter_digit_ratio: float = 0.50
    max_cid_codes: int = 0
    max_garbage_ratio: float = 0.01
    max_presentation_form_ratio: float = 0.20
    reversed_min_evidence: int = 3
    reversed_min_share: float = 0.20
    arabic_min_tokens: int = 10
    max_single_letter_arabic_ratio: float = 0.10
    punct_order_min_evidence: int = 3
    punct_before_min_share: float = 0.50
    bad_sequence_min_evidence: int = 3
    bad_sequence_min_share: float = 0.01
    arabic_majority_share: float = 0.60
    row_direction_min_evidence: int = 3
    row_direction_min_share: float = 0.60
    arabic_indic_digits_route_to_vision: bool = True
    scanned_image_coverage: float = 0.60
    blank_max_ink_ratio: float = 0.003

    @classmethod
    def load(cls, path: Path | None = None) -> TextLayerConfig:
        cfg = yaml.safe_load((path or CONFIG_DIR / "routing.yaml").read_text(encoding="utf-8"))
        return cls(**cfg.get("text_layer", {}))


@lru_cache
def default_config() -> TextLayerConfig:
    return TextLayerConfig.load()


@dataclass(frozen=True)
class TextVerdict:
    ok: bool
    reason: str
    signals: dict[str, float | int]


def _reversal_markers(text: str) -> tuple[int, int]:
    """(forward, reversed) evidence from letters whose position in a word is fixed in Arabic:
    ة and ى only end a word, and the article ال only starts one (words of 4+ letters).
    A visual-order layer flips them: ة/ى at the start, لا at the end."""
    fwd = rev = 0
    for w in _AR_WORD.findall(_DIACRITICS.sub("", text)):
        if len(w) < 2:  # single letters are fragmentation, not order evidence
            continue
        if w[-1] in "ةى":
            fwd += 1
        if w[0] in "ةى":
            rev += 1
        if len(w) >= 4 and w.startswith("ال"):
            fwd += 1
        if len(w) >= 4 and w.endswith("لا"):
            rev += 1
    return fwd, rev


def analyze_text(text: str, cfg: TextLayerConfig | None = None) -> TextVerdict:
    cfg = cfg or default_config()
    compact = "".join(text.split())
    n = len(compact)
    letters_digits = sum(1 for c in compact if unicodedata.category(c)[0] in "LN")
    ar_letters = len(_AR_LETTER.findall(text))
    pres = len(_AR_PRES.findall(text))
    fwd, rev = _reversal_markers(text)
    ar_tokens = _AR_WORD.findall(_DIACRITICS.sub("", text))
    single = sum(1 for w in ar_tokens if len(w) == 1 and w != "و")
    p_before, p_after = len(_PUNCT_BEFORE_WORD.findall(text)), len(_PUNCT_AFTER_WORD.findall(text))
    bad_seq = len(_BAD_SEQ.findall(text))
    ar_first = ar_last = 0
    for line in text.splitlines():
        toks = line.split()
        if len(toks) < 2:
            continue
        first_ar, last_ar = bool(_AR_LETTER.search(toks[0])), bool(_AR_LETTER.search(toks[-1]))
        if first_ar and not last_ar:
            ar_first += 1
        elif last_ar and not first_ar:
            ar_last += 1
    latin_letters = len(re.findall(r"[A-Za-z]", text))
    arabic_majority = ar_letters >= cfg.arabic_majority_share * max(1, ar_letters + latin_letters)
    s: dict[str, float | int] = {
        "chars": n,
        "letter_digit_ratio": round(letters_digits / n, 3) if n else 0.0,
        "cid_codes": len(_CID.findall(text)),
        "garbage_ratio": round((len(_GARBAGE.findall(text)) + len(_MOJIBAKE.findall(text))) / n, 4) if n else 0.0,
        "arabic_letters": ar_letters,
        "presentation_form_ratio": round(pres / (ar_letters + pres), 3) if ar_letters + pres else 0.0,
        "reversal_fwd": fwd,
        "reversal_rev": rev,
        "arabic_tokens": len(ar_tokens),
        "single_letter_arabic_ratio": round(single / len(ar_tokens), 3) if ar_tokens else 0.0,
        "punct_before_word": p_before,
        "punct_after_word": p_after,
        "bad_arabic_sequences": bad_seq,
        "rows_arabic_first": ar_first,
        "rows_arabic_last": ar_last,
        "arabic_indic_digits": len(_AR_INDIC_DIGIT.findall(text)),
    }
    checks: list[tuple[bool, str]] = [
        (n <= cfg.min_text_chars, "no_text_layer"),
        (s["cid_codes"] > cfg.max_cid_codes, "cid_codes"),
        (s["garbage_ratio"] > cfg.max_garbage_ratio, "replacement_or_mojibake"),
        (s["letter_digit_ratio"] < cfg.min_letter_digit_ratio, "low_letter_digit_ratio"),
        (s["presentation_form_ratio"] > cfg.max_presentation_form_ratio, "presentation_forms"),
        (rev >= cfg.reversed_min_evidence and rev / (fwd + rev) >= cfg.reversed_min_share, "reversed_arabic_words"),
        (len(ar_tokens) >= cfg.arabic_min_tokens
         and s["single_letter_arabic_ratio"] > cfg.max_single_letter_arabic_ratio, "fragmented_arabic_words"),
        (p_before >= cfg.punct_order_min_evidence
         and p_before / (p_before + p_after) >= cfg.punct_before_min_share, "reversed_word_order"),
        (arabic_majority and ar_last >= cfg.row_direction_min_evidence
         and ar_last / (ar_first + ar_last) >= cfg.row_direction_min_share, "reversed_word_order"),
        (bad_seq >= cfg.bad_sequence_min_evidence
         and bad_seq / max(1, len(ar_tokens)) >= cfg.bad_sequence_min_share, "broken_arabic_ligatures"),
        (cfg.arabic_indic_digits_route_to_vision and s["arabic_indic_digits"] > 0, "arabic_indic_digits_in_text_layer"),
    ]
    for failed, reason in checks:
        if failed:
            return TextVerdict(False, reason, s)
    return TextVerdict(True, "text_layer_ok", s)


# --------------------------------------------------------------------------- PDF pages

PageKind = Literal["text", "vision", "blank"]


@dataclass(frozen=True)
class PageVerdict:
    kind: PageKind
    reason: str
    signals: dict[str, float | int]

    def as_dict(self) -> dict:
        return asdict(self)


def _image_coverage(page) -> float:  # noqa: ANN001 (pymupdf.Page)
    area = page.rect.width * page.rect.height or 1.0
    covered = 0.0
    for info in page.get_image_info():
        r = page.rect & info["bbox"]  # clip to the page
        if not r.is_empty:
            covered += r.width * r.height
    return min(1.0, covered / area)


def _ink_ratio(page) -> float:  # noqa: ANN001
    import pymupdf

    pix = page.get_pixmap(dpi=30, colorspace=pymupdf.csGRAY, alpha=False)
    samples = pix.samples
    dark = len(samples) - len(samples.translate(None, bytes(range(200))))
    return dark / max(1, len(samples))


def classify_page(page, cfg: TextLayerConfig | None = None) -> PageVerdict:  # noqa: ANN001 (pymupdf.Page)
    """Decide text / vision / blank for one PDF page. Reads only this page; no disk."""
    cfg = cfg or default_config()
    tv = analyze_text(page.get_text("text"), cfg)
    coverage = _image_coverage(page)
    signals = {**tv.signals, "image_coverage": round(coverage, 3)}
    if tv.reason == "no_text_layer":
        ink = _ink_ratio(page)
        signals["ink_ratio"] = round(ink, 4)
        if coverage == 0.0 and ink < cfg.blank_max_ink_ratio:
            return PageVerdict("blank", "blank_page", signals)
        return PageVerdict("vision", "no_text_layer", signals)
    if not tv.ok:
        return PageVerdict("vision", tv.reason, signals)
    if coverage >= cfg.scanned_image_coverage:
        return PageVerdict("vision", "ocr_text_layer_on_scan", signals)
    return PageVerdict("text", "text_layer_ok", signals)
