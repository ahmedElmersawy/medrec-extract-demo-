"""Per-page branch decision + route trace.

PDF pages use the shared text-layer check `medrec.textlayer.classify_page` (D44/D45), the same
code `scripts/datasets/check_text_layer.py` runs, so the router and the data check agree.
"""

from __future__ import annotations

import pymupdf

from medrec.textlayer import GARBLED_REASONS, TextLayerConfig, classify_page

from app.services.result import PageRoute

__all__ = ["GARBLED_REASONS", "route_pdf", "route_images", "route_docx"]

_BRANCH = {"text": "pdf_text", "vision": "vision", "blank": "skipped"}


def route_pdf(doc: pymupdf.Document, cfg: TextLayerConfig | None = None) -> list[PageRoute]:
    routes = []
    for page in doc:
        v = classify_page(page, cfg)
        routes.append(PageRoute(page.number + 1, _BRANCH[v.kind], v.reason, dict(v.signals)))  # type: ignore[arg-type]
    return routes


def route_images(n_pages: int, reason: str = "image_input") -> list[PageRoute]:
    return [PageRoute(i, "vision", reason) for i in range(1, n_pages + 1)]


def route_docx(has_text: bool, n_images: int) -> list[PageRoute]:
    if has_text:
        return [PageRoute(1, "docx_text", "docx")]
    if n_images:  # e.g. scanned pages pasted into Word
        return route_images(n_images, "docx_images_only")
    return [PageRoute(1, "skipped", "docx_empty")]
