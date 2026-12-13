#!/usr/bin/env python3
"""Report what ground truth a downloaded dataset contains (Gap 6, step 1).

For every annotation-like file (csv, tsv, json, jsonl, parquet, xlsx, xml, txt) it prints the row count
and the column names / keys, guesses which output field each column maps to, and lists columns whose
NAMES look like patient identifiers. It never prints cell values (they may be patient data).
The guess is a starting point for the field-mapping table, not a verdict.

Usage:
    uv run python scripts/datasets/inspect_truth.py data/external/clinocr/raw data/external/egypt_labs/raw
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ANNOT = {".csv", ".tsv", ".json", ".jsonl", ".parquet", ".xlsx", ".xml", ".txt"}
IMG = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".pdf", ".heic", ".webp", ".bmp", ".docx"}
SKIP_NAMES = {"readme", "license", "licence", "notice", "audit_log", ".gitattributes", ".gitignore"}

FIELD_HINTS = {
    "test_name": ["test", "analyte", "parameter", "investigation"],
    "value": ["value", "result"],
    "unit": ["unit"],
    "reference_range": ["range", "reference", "normal"],
    "flag": ["flag", "abnormal", "h/l"],
    "report_date": ["date"],
    "organization": ["lab", "hospital", "clinic", "organization", "issuer"],
    "medications[].name": ["drug", "medicine", "medication"],
    "medications[].dosage": ["dose", "dosage", "strength"],
    "medications[].frequency": ["freq", "times"],
    "medications[].duration": ["duration", "days"],
    "medications[].route": ["route"],
    "full_text": ["text", "transcript", "ocr", "markdown", "gt", "ground_truth"],
    "bbox": ["bbox", "box", "x1", "polygon", "points"],
    "image": ["image", "img", "file", "path"],
}
# Column NAMES that suggest patient identifiers (values are never read or printed).
PHI_HINTS = ["patient", "name", "mrn", "national", "phone", "mobile", "address", "dob", "birth", "ssn", "iqama"]


def keys_of(path: Path) -> tuple[int, list[str]]:
    s = path.suffix.lower()
    try:
        if s in {".csv", ".tsv"}:
            with path.open(encoding="utf-8", errors="replace") as f:
                r = csv.reader(f, delimiter="\t" if s == ".tsv" else ",")
                header = next(r, [])
                return sum(1 for _ in r), header
        if s == ".jsonl":
            lines = [ln for ln in path.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
            first = json.loads(lines[0]) if lines else {}
            return len(lines), sorted(first) if isinstance(first, dict) else []
        if s == ".json":
            d = json.loads(path.read_text(encoding="utf-8", errors="replace"))
            if isinstance(d, list):
                return len(d), sorted(d[0]) if d and isinstance(d[0], dict) else []
            return 1, sorted(d) if isinstance(d, dict) else []
        if s == ".parquet":
            import pyarrow.parquet as pq

            meta = pq.ParquetFile(path)
            return meta.metadata.num_rows, list(meta.schema_arrow.names)  # schema only, no rows read
        if s == ".xlsx":
            import openpyxl

            wb = openpyxl.load_workbook(path, read_only=True)
            try:
                rows = wb.active.iter_rows(values_only=True)
                header = [str(c) for c in next(rows, [])]
                return sum(1 for _ in rows), header
            finally:
                wb.close()
        return len(path.read_text(encoding="utf-8", errors="replace").splitlines()), []
    except Exception as e:  # report, don't crash
        return -1, [f"(error: {type(e).__name__})"]


def guess(cols: list[str]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for field, hints in FIELD_HINTS.items():
        hit = [c for c in cols if any(h in c.lower() for h in hints)]
        if hit:
            out[field] = hit
    return out


def phi_like(cols: list[str]) -> list[str]:
    return [c for c in cols if any(h in c.lower() for h in PHI_HINTS)]


def inspect(root: Path) -> dict:
    files = [p for p in root.rglob("*") if p.is_file() and ".cache" not in p.parts]
    exts = Counter(p.suffix.lower() for p in files)
    ann = [p for p in files if p.suffix.lower() in ANNOT and p.stem.lower() not in SKIP_NAMES]
    report = {"root": str(root), "files_by_type": dict(exts.most_common()),
              "documents": sum(v for k, v in exts.items() if k in IMG), "annotations": []}
    txt = [p for p in ann if p.suffix.lower() == ".txt"]
    for p in sorted(set(ann) - set(txt)):
        n, cols = keys_of(p)
        report["annotations"].append({"file": str(p.relative_to(root)), "rows": n, "columns": cols[:40],
                                      "maps": guess(cols), "phi_like_columns": phi_like(cols)})
    report["txt_files"] = len(txt)
    return report


def main(argv: list[str] | None = None) -> int:
    for root in map(Path, argv if argv is not None else sys.argv[1:]):
        r = inspect(root)
        print(f"\n=== {root}")
        print(f"files by type: {r['files_by_type']}  | documents: {r['documents']}")
        if not r["annotations"] and not r["txt_files"]:
            print("NO annotation-like files found -> truth: nothing (needs labelling)")
        for a in r["annotations"]:
            print(f"- {a['file']}  rows={a['rows']}  cols={a['columns']}")
            if a["maps"]:
                print(f"    maps -> {a['maps']}")
            if a["phi_like_columns"]:
                print(f"    PHI-like column NAMES (values not read): {a['phi_like_columns']}")
        if r["txt_files"]:
            print(f"- {r['txt_files']} .txt files (likely per-image transcripts)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
