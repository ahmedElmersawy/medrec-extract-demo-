#!/usr/bin/env python3
"""Report what ground truth a downloaded dataset actually contains (Gap 6, step 1).

Walks a dataset folder and, for every annotation-like file (csv, tsv, json,
jsonl, xlsx, xml, txt, md), prints its row count and columns/keys. Then it
guesses which of our JSON fields each column maps to. The guess is a starting
point for the field-mapping table, not a verdict.

Usage:
    python scripts/datasets/inspect_truth.py data/arabic_rx data/clinocr data/egypt_labs
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ANNOT = {".csv", ".tsv", ".json", ".jsonl", ".xlsx", ".xml", ".txt", ".md"}
IMG = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".pdf", ".heic", ".webp", ".bmp"}

FIELD_HINTS = {
    "test_name": ["test", "analyte", "parameter", "investigation"],
    "value": ["value", "result"],
    "unit": ["unit"],
    "reference_range": ["range", "reference", "normal"],
    "flag": ["flag", "abnormal", "h/l"],
    "report_date": ["date"],
    "organization": ["lab", "hospital", "clinic", "organization", "issuer"],
    "medications[].name": ["drug", "medicine", "medication", "name"],
    "medications[].dosage": ["dose", "dosage", "strength"],
    "medications[].frequency": ["freq", "times"],
    "medications[].duration": ["duration", "days"],
    "medications[].route": ["route"],
    "full_text": ["text", "transcript", "ocr", "markdown", "gt"],
    "bbox": ["bbox", "box", "x1", "polygon", "points"],
}


def keys_of(path: Path) -> tuple[int, list[str]]:
    s = path.suffix.lower()
    try:
        if s in {".csv", ".tsv"}:
            with path.open(encoding="utf-8", errors="replace") as f:
                r = csv.reader(f, delimiter="\t" if s == ".tsv" else ",")
                header = next(r, [])
                return sum(1 for _ in r), header
        if s == ".jsonl":
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
            first = json.loads(lines[0]) if lines else {}
            return len(lines), sorted(first) if isinstance(first, dict) else []
        if s == ".json":
            d = json.loads(path.read_text(encoding="utf-8", errors="replace"))
            if isinstance(d, list):
                return len(d), sorted(d[0]) if d and isinstance(d[0], dict) else []
            return 1, sorted(d) if isinstance(d, dict) else []
        if s == ".xlsx":
            try:
                import openpyxl
            except ImportError:
                return -1, ["(pip install openpyxl)"]
            ws = openpyxl.load_workbook(path, read_only=True).active
            rows = ws.iter_rows(values_only=True)
            header = [str(c) for c in next(rows, [])]
            return sum(1 for _ in rows), header
        return len(path.read_text(encoding="utf-8", errors="replace").splitlines()), []
    except Exception as e:  # report, don't crash
        return -1, [f"(error: {e})"]


def guess(cols: list[str]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for field, hints in FIELD_HINTS.items():
        hit = [c for c in cols if any(h in c.lower() for h in hints)]
        if hit:
            out[field] = hit
    return out


def main() -> None:
    for root in map(Path, sys.argv[1:]):
        print(f"\n=== {root}")
        exts = Counter(p.suffix.lower() for p in root.rglob("*") if p.is_file())
        n_img = sum(v for k, v in exts.items() if k in IMG)
        print(f"files by type: {dict(exts.most_common())}  | images/pdfs: {n_img}")
        ann = [p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in ANNOT]
        if not ann:
            print("NO annotation-like files found -> truth: nothing (needs labelling)")
        txt_sidecars = 0
        for p in sorted(ann):
            n, cols = keys_of(p)
            if p.suffix.lower() == ".txt" and not cols:
                txt_sidecars += 1
                continue
            print(f"- {p.relative_to(root)}  rows={n}  cols={cols[:25]}")
            g = guess(cols)
            if g:
                print(f"    maps -> {g}")
        if txt_sidecars:
            print(f"- {txt_sidecars} .txt files (likely per-image full-text transcripts)")


if __name__ == "__main__":
    main()
