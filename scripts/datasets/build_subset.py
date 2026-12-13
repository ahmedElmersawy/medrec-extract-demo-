#!/usr/bin/env python3
"""Build the stratified test subset: data/test_subset/<source_format>/<dataset>__<doc_id>.<ext> (+ truth).

    make subset        (or: uv run python scripts/datasets/build_subset.py)

From the DEV split of data/manifest.csv only (never the holdout). Seeded (20261203), reproducible.
Every category below gets at least MIN_PER_CELL documents, or all that exist in the dev split:
  source_format, language, handwritten, doc_type (lab / prescription / radiology / discharge / vaccination /
  form+other), and the negative / broken-text-layer cases. Then it fills up to about TARGET documents,
  spreading across datasets. Held datasets (patient-data check pending) are included but marked held=y:
  the eval runner sends them to a provider only if they are in CLEARED_DATASETS.
The folder is git-ignored; only subset_manifest.csv is committed.
"""
from __future__ import annotations

import csv
import hashlib
import json
import random
import shutil
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "test_subset"
SEED = 20261203
TARGET = 120
MIN_PER_CELL = 5
HELD = {"egypt_labs", "arabic_rx"}
SOURCES = ["egypt_labs", "arabic_rx", "clinocr", "clinocr_templates", "crelio_ar_sample", "ksu_sickleave_docx",
           "bh_moh_vacc_cert", "sa_moh_lung_protocol_neg", "synthetic", "synthetic_f0"]
DATASET_CAP = {"egypt_labs": 15, "clinocr": 20, "clinocr_templates": 6, "synthetic": 17}  # others: no cap
FIELDS = ["doc_id", "dataset", "source_format", "language", "doc_type", "handwritten", "pages", "file_bytes",
          "labeled", "licence", "eval_only", "held", "case", "path", "truth"]


def doc_type_group(t: str) -> str:
    return "form/other" if t in ("form", "other") else t


def case_of(r: dict) -> str:
    n = r["notes"]
    if "negative" in n:
        return "negative"
    if "broken" in r["doc_id"] or "broken text layer" in n or r["dataset"] in ("crelio_ar_sample",
                                                                                 "sa_moh_lung_protocol_neg"):
        return "broken_text_layer"
    if "mixed_pdf" in n:
        return "mixed_pdf"
    return "normal"


def categories(r: dict) -> list[tuple[str, str]]:
    return [("source_format", r["source_format"]), ("language", r["language"]), ("handwritten", r["handwritten"]),
            ("doc_type", doc_type_group(r["doc_type"])), ("case", case_of(r))]


def main() -> int:
    with (ROOT / "data" / "manifest.csv").open(encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["split"] == "dev" and r["dataset"] in SOURCES]
    missing = [s for s in SOURCES if not any(r["dataset"] == s for r in rows)]
    rng = random.Random(SEED)
    rows.sort(key=lambda r: hashlib.sha256(f"{SEED}:{r['doc_id']}".encode()).hexdigest())
    rows.sort(key=lambda r: r["labeled"] != "verified")  # prefer documents with verified truth (stable sort)

    chosen: list[dict] = []
    per_ds: Counter = Counter()

    def can_take(r: dict) -> bool:
        return r not in chosen and per_ds[r["dataset"]] < DATASET_CAP.get(r["dataset"], 10**6)

    def take(r: dict) -> None:
        chosen.append(r)
        per_ds[r["dataset"]] += 1

    # 1) every negative / broken case in dev (few, all valuable)
    for r in rows:
        if case_of(r) in ("negative", "broken_text_layer") and can_take(r):
            take(r)
    # 2) cover every category value to MIN_PER_CELL (or all that exist)
    avail = Counter(c for r in rows for c in categories(r))
    for _ in range(3):
        for cat in sorted(avail):
            have = sum(1 for r in chosen if cat in categories(r))
            need = min(MIN_PER_CELL, avail[cat]) - have
            for r in rows:
                if need <= 0:
                    break
                if cat in categories(r) and can_take(r):
                    take(r)
                    need -= 1
    # 3) fill to TARGET, round-robin over datasets
    pools = {ds: [r for r in rows if r["dataset"] == ds] for ds in SOURCES}
    while len(chosen) < TARGET and any(any(can_take(r) for r in p) for p in pools.values()):
        for ds in SOURCES:
            nxt = next((r for r in pools.get(ds, []) if can_take(r)), None)
            if nxt is not None and len(chosen) < TARGET:
                take(nxt)
    rng.shuffle(chosen)

    if OUT.exists():
        for p in OUT.iterdir():
            if p.is_dir():
                shutil.rmtree(p)
    OUT.mkdir(parents=True, exist_ok=True)
    out_rows = []
    for r in sorted(chosen, key=lambda r: (r["source_format"], r["dataset"], r["doc_id"])):
        src = ROOT / r["path"]
        if not src.exists():
            continue
        d = OUT / r["source_format"]
        d.mkdir(exist_ok=True)
        dst = d / f"{r['dataset']}__{r['doc_id']}{src.suffix.lower()}"
        shutil.copy2(src, dst)
        truth = ""
        if r["truth"]:
            t = d / f"{r['dataset']}__{r['doc_id']}.truth.json"
            data = json.loads((ROOT / r["truth"]).read_text(encoding="utf-8"))
            t.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
            truth = str(t.relative_to(ROOT))
        out_rows.append({"doc_id": r["doc_id"], "dataset": r["dataset"], "source_format": r["source_format"],
                         "language": r["language"], "doc_type": r["doc_type"], "handwritten": r["handwritten"],
                         "pages": r["pages"], "file_bytes": src.stat().st_size, "labeled": r["labeled"],
                         "licence": r["licence"], "eval_only": r["eval_only"],
                         "held": "y" if r["dataset"] in HELD else "n", "case": case_of(r),
                         "path": str(dst.relative_to(ROOT)), "truth": truth})
    with (OUT / "subset_manifest.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(out_rows)

    print(f"{len(out_rows)} documents -> {OUT.relative_to(ROOT)}/ (seed {SEED}, dev split only)")
    for key in ("source_format", "language", "handwritten", "doc_type", "case", "dataset"):
        c = Counter(doc_type_group(r[key]) if key == "doc_type" else r[key] for r in out_rows)
        print(f"  {key:14s} " + " · ".join(f"{k} {v}" for k, v in sorted(c.items())))
    held = sum(r["held"] == "y" for r in out_rows)
    print(f"  held (not sent to a provider until cleared): {held}")
    if missing:
        print(f"  not available in the dev split: {', '.join(missing)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
