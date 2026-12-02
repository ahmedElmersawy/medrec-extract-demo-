#!/usr/bin/env python3
"""Build the egypt_labs labelling queue (Gap 6, step 3). No API calls.

- Groups report images by scan type (pdf-to-image / scanner / mobile) using the
  folder or file name. Adjust SCAN_TYPES if the local layout differs.
- Draws N reports with a fixed seed, stratified proportionally with at least 1 per type.
- Writes one empty truth stub per report in data/truth/egypt_labs/<id>.json with
  status "todo". The optional vision-model pre-fill (run only after you add API
  keys and confirm) should set status "draft". After hand review, set "verified".
  Only "verified" counts toward accuracy.
- Writes reports/labeling_queue.md as the checklist.

Usage:
    python scripts/datasets/make_labeling_queue.py --src data/egypt_labs --n 40 --seed 20261202
"""
from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXTS = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".pdf"}
SCAN_TYPES = {  # keyword in path (lower-case) -> stratum; first match wins, so specific keys first
    "mobile": "mobile",
    "phone": "mobile",
    "camera": "mobile",
    "pdf": "pdf_to_image",
    "scan": "scanner",
}
STUB = {
    "status": "todo",  # todo -> draft (model pre-fill) -> verified (human)
    "report_date": None,
    "organization": None,
    "tests": [],  # {test_name, value, unit, reference_range, flag}
    "reviewer": None,
    "notes": "",
}


def stratum(p: Path) -> str:
    s = str(p).lower()
    for k, v in SCAN_TYPES.items():
        if k in s:
            return v
    return "unknown"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, default=ROOT / "data" / "egypt_labs")
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--seed", type=int, default=20261202)
    args = ap.parse_args()

    files = sorted(p for p in args.src.rglob("*") if p.suffix.lower() in EXTS)
    groups: dict[str, list[Path]] = defaultdict(list)
    for p in files:
        groups[stratum(p)].append(p)
    if not files:
        raise SystemExit(f"no reports under {args.src}")

    rng = random.Random(args.seed)
    total = len(files)
    quota = {k: max(1, round(args.n * len(v) / total)) for k, v in groups.items()}
    while sum(quota.values()) > args.n:  # trim largest first
        k = max(quota, key=quota.get)
        quota[k] -= 1
    picked = []
    for k in sorted(groups):
        picked += [(k, p) for p in rng.sample(groups[k], min(quota[k], len(groups[k])))]

    truth_dir = ROOT / "data" / "truth" / "egypt_labs"
    truth_dir.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Labelling queue: egypt_labs",
        "",
        f"Seed `{args.seed}`, {len(picked)} reports, stratified by scan type: "
        + ", ".join(f"{k}={sum(1 for s, _ in picked if s == k)}/{len(groups[k])}" for k in sorted(groups)),
        "",
        "Status flow: `todo` -> `draft` (vision-model pre-fill, only after API keys are added and you confirm) "
        "-> `verified` (you checked every field against the image). **Only `verified` counts.** "
        "Target: at least 10 verified, ideally spread across all three scan types.",
        "",
        "| # | id | scan type | file | truth file | status |",
        "|---|---|---|---|---|---|",
    ]
    for i, (k, p) in enumerate(picked, 1):
        rid = p.stem
        tf = truth_dir / f"{rid}.json"
        if not tf.exists():
            tf.write_text(json.dumps({"id": rid, "source": str(p.relative_to(ROOT)), **STUB},
                                     ensure_ascii=False, indent=2), encoding="utf-8")
        status = json.loads(tf.read_text(encoding="utf-8")).get("status", "todo")
        lines.append(f"| {i} | {rid} | {k} | `{p.relative_to(ROOT)}` | `{tf.relative_to(ROOT)}` | {status} |")
    out = ROOT / "reports" / "labeling_queue.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out} and {len(picked)} truth stubs in {truth_dir}")
    if "unknown" in groups:
        print(f"warning: {len(groups['unknown'])} files had no scan-type keyword; edit SCAN_TYPES")


if __name__ == "__main__":
    main()
