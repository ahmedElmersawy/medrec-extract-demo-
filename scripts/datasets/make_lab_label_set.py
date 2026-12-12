#!/usr/bin/env python3
"""Build the lab-report labelling set (accuracy proof, gap 2). No API calls.

    .venv/bin/python scripts/datasets/make_lab_label_set.py

Picks 50 real Egyptian lab reports (the 40 already queued in data/external/egypt_labs/truth + 10 more, drawn with a
fixed seed from the rest) and 15 ClinOCR lab pages (made-up patients on realistic layouts; chosen to cover clean,
handwriting, poor scan, rotated, tables and mixed). Copies them to downloaded_test_data/labelling_labs/images/ as
L001.jpg ... and writes index.json (id -> source). Git-ignored: these are real reports.
"""
from __future__ import annotations

import json
import random
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "downloaded_test_data" / "labelling_labs"
EG = ROOT / "data/external/egypt_labs"
CLIN = ROOT / "data/external/clinocr/docs"
SEED = 20261207
# ClinOCR lab templates: 6 (lab report), 11, 12, 15 (lab tables)
CLINOCR_PICK = ["normal_t6_s1", "normal_t6_s5", "handwriting_t6_s2", "handwriting_t6_s6", "poor_t6_s3",
                "poor_t6_s7", "rotated_t6_s4", "rotated_t6_s8", "tables_t11_s1", "tables_t11_s5",
                "tables_t12_s2", "tables_t15_s3", "tables_t15_s7", "mixed_t11_s1", "mixed_t15_s2"]


def main() -> int:
    (OUT / "images").mkdir(parents=True, exist_ok=True)
    queued = [json.loads(p.read_text())["source"] for p in sorted((EG / "truth").glob("*.truth.json"))]
    rest = sorted(str(p.relative_to(ROOT)) for p in (EG / "raw").rglob("*.jpg") if str(p.relative_to(ROOT)) not in queued)
    extra = random.Random(SEED).sample(rest, 10)
    clin = []
    for name in CLINOCR_PICK:
        hits = sorted(CLIN.glob(f"clinocr_{name}.*"))
        if not hits:  # rotated/poor subsets may use another sample number: take the template's first
            sub, t, _ = name.split("_")
            hits = sorted(CLIN.glob(f"clinocr_{sub}_{t}_s*.*"))
        if hits and str(hits[0].relative_to(ROOT)) not in clin:
            clin.append(str(hits[0].relative_to(ROOT)))
    index = {}
    for i, src in enumerate(queued + extra + clin, 1):
        lid = f"L{i:03d}"
        dst = OUT / "images" / f"{lid}{Path(src).suffix.lower()}"
        shutil.copyfile(ROOT / src, dst)
        index[lid] = {"source": src, "image": dst.name,
                      "group": "lab_egypt_real" if "egypt" in src else "lab_clinocr_madeup"}
    (OUT / "index.json").write_text(json.dumps(index, indent=1), encoding="utf-8")
    n_eg = sum(v["group"] == "lab_egypt_real" for v in index.values())
    print(f"{len(index)} documents ({n_eg} Egypt real, {len(index) - n_eg} ClinOCR) -> {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
