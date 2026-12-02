"""Per-page branch decision + route trace.

Milestone-2 rule (the spec's baseline): a PDF page is native text when it has > 50 non-space
characters. Milestone 3 replaces `_pdf_page_route` with the shared Arabic-aware check
(`medrec/textlayer.py`, D44/D45); the reasons below are the vocabulary it will use.
"""

from __future__ import annotations

import pymupdf

from app.services.pdf_reader import page_text
from app.services.result import PageRoute

MIN_TEXT_CHARS = 50

# Vision fallbacks caused by a text layer that exists but cannot be trusted -> review trigger.
GARBLED_REASONS: frozenset[str] = frozenset({
    "low_letter_digit_ratio",
    "cid_codes",
    "replacement_or_mojibake",
    "presentation_forms",
    "reversed_arabic_words",
    "arabic_indic_digits_in_text_layer",
})


def _pdf_page_route(page: pymupdf.Page) -> PageRoute:
    n = len("".join(page_text(page).split()))
    if n > MIN_TEXT_CHARS:
        return PageRoute(page.number + 1, "pdf_text", "text_layer_ok", {"chars": n})
    return PageRoute(page.number + 1, "vision", "no_text_layer", {"chars": n})


def route_pdf(doc: pymupdf.Document) -> list[PageRoute]:
    return [_pdf_page_route(p) for p in doc]


def route_images(n_pages: int) -> list[PageRoute]:
    return [PageRoute(i, "vision", "image_input") for i in range(1, n_pages + 1)]


def route_docx() -> list[PageRoute]:
    return [PageRoute(1, "docx_text", "docx")]
