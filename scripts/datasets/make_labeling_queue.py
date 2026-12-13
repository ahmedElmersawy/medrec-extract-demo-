#!/usr/bin/env python3
"""Build the egypt_labs labelling queue (Gap 6, step 3). No API calls.

- Groups report images by scan type using the path BELOW --src only (never the repo path, never the
  file extension). The Mendeley v2 release has no scan-type folders (only Train/ and Test/), so every
  file lands in "unknown"; each such path is logged to reports/labeling_queue_unknown.txt, and the
  draw is then stratified by the dataset's own Train/Test folders instead.
- Draws N reports with a fixed seed (proportional, at least 1 per stratum).
- Writes one truth stub per report in the part-1 truth format plus "status": "todo", next to the
  dataset (data/external/<id>/truth/, git-ignored: filled stubs hold values from real reports).
  todo -> draft (optional model pre-fill, only after keys + your OK) -> verified (you checked every field).
  Only "verified" counts toward accuracy.
- Writes reports/labeling_queue.md as the checklist.

Usage:
    uv run python scripts/datasets/make_labeling_queue.py --src data/external/egypt_labs/raw --n 40 --seed 20261202
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXTS = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".pdf"}
# keyword in the path below --src (lower-case, extension removed) -> stratum; first match wins
SCAN_TYPES = [
    ("mobile", "mobile"), ("phone", "mobile"), ("camera", "mobile"),
    ("scanner", "scanner"), ("scanned", "scanner"), ("scan", "scanner"),
    ("pdf_to_image", "pdf_to_image"), ("pdf-to-image", "pdf_to_image"), ("pdftoimage", "pdf_to_image"),
]


def stub(doc_id: str, rel_source: str) -> dict:
    return {
        "document_id": doc_id, "status": "todo", "source": rel_source, "file_sha256": None,
        "doc_type": "lab", "document_type": "laboratory_report", "language": None, "page_count": 1,
        "report_date_raw": None, "report_date": None, "organization": None,
        "results": [],      # {test_name_raw, value_raw, unit_raw, ref_range_raw, flag_printed, page}
        "medications": [],
        "reviewer": None, "notes": "",
        "generator": {"synthetic": False},
    }


def stratum(p: Path, src: Path) -> str:
    rel = str(p.relative_to(src).with_suffix("")).lower()
    for key, name in SCAN_TYPES:
        if key in rel:
            return name
    return "unknown"


def doc_id(rel: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", rel.lower()).strip("_")[:40]
    return f"{slug}_{hashlib.sha1(rel.encode()).hexdigest()[:6]}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, default=ROOT / "data" / "external" / "egypt_labs" / "raw")
    ap.add_argument("--dataset", default="egypt_labs")
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--seed", type=int, default=20261202)
    args = ap.parse_args(argv)
    src = args.src.resolve()
    files = sorted(p for p in src.rglob("*") if p.is_file() and p.suffix.lower() in EXTS)
    if not files:
        print(f"[skip] no reports under {args.src} (dataset not downloaded)")
        return 0

    scan = {p: stratum(p, src) for p in files}
    unknown = [p for p in files if scan[p] == "unknown"]
    if unknown:
        log = ROOT / "reports" / "labeling_queue_unknown.txt"
        log.write_text("\n".join(str(p.relative_to(src)) for p in unknown) + "\n", encoding="utf-8")
        print(f"warning: {len(unknown)}/{len(files)} files have no scan-type keyword (logged to "
              f"{log.relative_to(ROOT)}); stratifying by top-level folder instead")
    use_folders = len(unknown) == len(files)
    depth = 0  # first folder level that actually varies (skips single wrapper folders like "bygfmk4rx9-2")
    while use_folders and len({p.relative_to(src).parts[depth] for p in files
                               if len(p.relative_to(src).parts) > depth + 1}) == 1:
        depth += 1
    groups: dict[str, list[Path]] = defaultdict(list)
    for p in files:
        parts = p.relative_to(src).parts
        key = (parts[depth] if len(parts) > depth + 1 else "(root)") if use_folders else scan[p]
        groups[key].append(p)

    rng = random.Random(args.seed)
    quota = {k: max(1, round(args.n * len(v) / len(files))) for k, v in groups.items()}
    while sum(quota.values()) > args.n:
        quota[max(quota, key=quota.get)] -= 1
    picked: list[tuple[str, Path]] = []
    for k in sorted(groups):
        picked += [(k, p) for p in rng.sample(groups[k], min(quota[k], len(groups[k])))]

    truth_dir = ROOT / "data" / "external" / args.dataset / "truth"
    truth_dir.mkdir(parents=True, exist_ok=True)
    label = "dataset folder" if use_folders else "scan type"
    lines = [
        f"# Labelling queue: {args.dataset}", "",
        f"Seed `{args.seed}`, {len(picked)} reports, stratified by {label}: "
        + ", ".join(f"{k}={sum(1 for s, _ in picked if s == k)}/{len(groups[k])}" for k in sorted(groups)),
        "",
        "Scan type (pdf-to-image / scanner / mobile) is not recorded in the Mendeley v2 file layout, so it is "
        "`unknown` for every file (list: `reports/labeling_queue_unknown.txt`)." if use_folders else "",
        "",
        ("Status flow: `todo` -> `draft` (vision-model pre-fill, only after API keys are added and you confirm) "
        "-> `verified` (you checked every field against the image). **Only `verified` counts.** "
        "Target: at least 10 verified."),
        "",
        "Truth files are git-ignored (they will hold values from real reports).",
        "",
        "| # | id | stratum | file (below the dataset folder) | status |",
        "|---|---|---|---|---|",
    ]
    for i, (k, p) in enumerate(picked, 1):
        rel = str(p.relative_to(src))
        did = doc_id(rel)
        tf = truth_dir / f"{did}.truth.json"
        if not tf.exists():
            src_rel = str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else rel
            tf.write_text(json.dumps(stub(did, src_rel), ensure_ascii=False, indent=2), encoding="utf-8")
        status = json.loads(tf.read_text(encoding="utf-8")).get("status", "todo")
        lines.append(f"| {i} | `{did}` | {k} | `{rel}` | {status} |")
    out = ROOT / "reports" / "labeling_queue.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)} and {len(picked)} truth stubs in {truth_dir.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
