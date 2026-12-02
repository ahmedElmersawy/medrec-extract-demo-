#!/usr/bin/env python3
"""Check whether PDFs have a usable text layer, page by page, with Arabic-specific checks.

This is a thin CLI over `medrec/textlayer.py`, the SAME check the ingestion router uses (D44), so
"broken" means the same thing here and in the service. It reads text with PyMuPDF (no poppler).
Thresholds live in config/routing.yaml -> text_layer.

Per page: text (usable) | vision (+ reason) | blank. Per document:
  ok              every non-blank page has a usable text layer
  no_text         no page has a text layer (scans/photos)
  suspect_broken  at least one page has a text layer that cannot be trusted (garbled reason)
  ocr_layer       text exists only as a scanner's OCR layer over page images
  mixed           some pages native text, others image-only

Prints numbers and reasons only, never document text.

Usage:
    uv run python scripts/datasets/check_text_layer.py data/external/*/raw/*.pdf --csv reports/text_layer.csv
    uv run python scripts/datasets/check_text_layer.py file.pdf --pages      # one line per page
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import pymupdf

from medrec.textlayer import GARBLED_REASONS, classify_page


def check_pdf(path: Path) -> dict:
    try:
        doc = pymupdf.open(path)
    except Exception as e:  # report, don't crash the batch
        return {"file": str(path), "verdict": "unreadable", "pages": 0, "error": type(e).__name__, "page_results": []}
    with doc:
        if doc.needs_pass:
            return {"file": str(path), "verdict": "encrypted", "pages": doc.page_count, "error": "",
                    "page_results": []}
        pages = [classify_page(p) for p in doc]
    reasons = [p.reason for p in pages]
    kinds = {p.kind for p in pages} - {"blank"}
    if any(r in GARBLED_REASONS for r in reasons):
        verdict = "suspect_broken"
    elif kinds == {"text"}:
        verdict = "ok"
    elif "ocr_text_layer_on_scan" in reasons and "text" not in kinds:
        verdict = "ocr_layer"
    elif "text" in kinds:
        verdict = "mixed"
    else:
        verdict = "no_text"
    worst = next((r for r in reasons if r in GARBLED_REASONS), "")
    return {"file": str(path), "verdict": verdict, "pages": len(pages), "error": "",
            "text_pages": sum(p.kind == "text" for p in pages),
            "vision_pages": sum(p.kind == "vision" for p in pages),
            "blank_pages": sum(p.kind == "blank" for p in pages),
            "first_broken_reason": worst,
            "page_results": [{"page": i, "kind": p.kind, "reason": p.reason, **p.signals}
                             for i, p in enumerate(pages, start=1)]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdfs", nargs="+", type=Path)
    ap.add_argument("--csv", type=Path, help="write one row per document (and per page with --pages)")
    ap.add_argument("--pages", action="store_true", help="also report every page")
    args = ap.parse_args(argv)
    rows: list[dict] = []
    for pdf in args.pdfs:
        r = check_pdf(pdf)
        print(f"{r['verdict']:15s} pages={r['pages']:<4} text={r.get('text_pages', 0):<3} "
              f"vision={r.get('vision_pages', 0):<3} blank={r.get('blank_pages', 0):<3} "
              f"{r.get('first_broken_reason', ''):34s} {pdf}")
        if args.pages:
            for p in r["page_results"]:
                print(f"    p{p['page']:<3} {p['kind']:6s} {p['reason']:34s} chars={p['chars']} "
                      f"ld={p['letter_digit_ratio']} pres={p['presentation_form_ratio']} "
                      f"rev={p['reversal_rev']}/{p['reversal_fwd']} 1ch={p['single_letter_arabic_ratio']} "
                      f"ai_digits={p['arabic_indic_digits']} img={p['image_coverage']}")
        doc_row = {k: v for k, v in r.items() if k != "page_results"}
        rows.append({"level": "document", "page": "", **doc_row})
        if args.pages:
            rows += [{"level": "page", "file": r["file"], **p} for p in r["page_results"]]
    if args.csv and rows:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        fields: list[str] = []
        for row in rows:
            fields += [k for k in row if k not in fields]
        with args.csv.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
