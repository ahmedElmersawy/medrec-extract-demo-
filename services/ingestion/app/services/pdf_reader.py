"""PDF access in memory: per-page text and page rendering. Nothing is written to disk."""

from __future__ import annotations

import pymupdf


def open_pdf(data: bytes) -> pymupdf.Document:
    return pymupdf.open(stream=data, filetype="pdf")


def page_text(page: pymupdf.Page) -> str:
    return page.get_text("text")


def render_page(page: pymupdf.Page, *, dpi: int, max_edge: int) -> bytes:
    """PNG of the page at `dpi`, capped so the long edge is <= max_edge pixels (D40).
    Rendering straight at the capped scale gives the same pixels as render-then-downscale,
    without the 300-DPI intermediate in memory."""
    long_edge_pt = max(page.rect.width, page.rect.height)
    zoom = min(dpi / 72.0, max_edge / long_edge_pt)
    pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
    return pix.tobytes("png")
