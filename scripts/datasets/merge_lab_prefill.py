#!/usr/bin/env python3
"""Merge the two model drafts of each lab report into one pre-filled answer for a person to check.

    .venv/bin/python scripts/datasets/merge_lab_prefill.py

Reads downloaded_test_data/labelling_labs/prefill/{opus,haiku}/<id>.json and writes answers/<id>.json with
status "draft". Rows are lined up by test name. Each row gets "check":
  agree    both models read the same name, value, unit, range and flag   -> glance
  differs  both models found the row but read something differently       -> look closely ("other" holds the 2nd reading)
  one      only one model found the row                                    -> is it really on the page?
  unsure   a model marked its own reading as hard to read                  -> look closely
Answers a person already saved (status "in_progress" or "verified") are never overwritten.
"""
from __future__ import annotations

import difflib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "downloaded_test_data" / "labelling_labs"
FIELDS = ("test_name_raw", "value_raw", "unit_raw", "ref_range_raw", "flag_printed")


def norm(v: object) -> str:
    return re.sub(r"\s+", "", str(v or "")).casefold()


def same_field(k: str, a: object, b: object) -> bool:
    """Equal after removing spaces/case. For the name and the flag, also equal when one model only added a
    description after the printed text ("Neutrophils" vs "Neutrophils (percent)", "↑" vs "↑ (red up arrow)"):
    the first model's reading, as printed, is kept. Values, units and ranges must match exactly."""
    na, nb = norm(a), norm(b)
    if na == nb:
        return True
    if k in ("test_name_raw", "flag_printed") and na and nb:
        short, long_ = sorted((na, nb), key=len)
        return long_.startswith(short) and long_[len(short)] in "(-–:"
    return False


def load(model: str, lid: str) -> dict | None:
    p = D / "prefill" / model / f"{lid}.json"
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
    except json.JSONDecodeError:
        return None


def merge(a: dict | None, b: dict | None) -> tuple[list[dict], dict]:
    ra, rb = (a or {}).get("results") or [], (b or {}).get("results") or []
    if not a or not b:
        rows = [{**{k: r.get(k) for k in FIELDS}, "check": "one", "found_by": "opus" if a else "haiku"} for r in ra or rb]
        return rows, {}
    sm = difflib.SequenceMatcher(a=[norm(r.get("test_name_raw")) for r in ra],
                                 b=[norm(r.get("test_name_raw")) for r in rb], autojunk=False)
    rows: list[dict] = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        pairs = list(zip(range(i1, i2), range(j1, j2))) if op in ("equal", "replace") else []
        for i, j in pairs:
            x, y = ra[i], rb[j]
            same = all(same_field(k, x.get(k), y.get(k)) for k in FIELDS)
            row = {k: x.get(k) for k in FIELDS}
            row["check"] = "unsure" if (x.get("unsure") or y.get("unsure")) else ("agree" if same else "differs")
            if not same:
                row["other"] = {k: y.get(k) for k in FIELDS if not same_field(k, x.get(k), y.get(k))}
            rows.append(row)
        used_a = {i for i, _ in pairs}
        used_b = {j for _, j in pairs}
        for i in range(i1, i2):
            if i not in used_a:
                rows.append({**{k: ra[i].get(k) for k in FIELDS}, "check": "one", "found_by": "opus"})
        for j in range(j1, j2):
            if j not in used_b:
                rows.append({**{k: rb[j].get(k) for k in FIELDS}, "check": "one", "found_by": "haiku"})
    head = {}
    for k in ("organization", "report_date_raw"):
        va, vb = a.get(k), b.get(k)
        head[k] = {"value": va if va is not None else vb, "check": "agree" if norm(va) == norm(vb) else "differs",
                   "other": vb if norm(va) != norm(vb) else None}
    return rows, head


def main() -> int:
    index = json.loads((D / "index.json").read_text())
    (D / "answers").mkdir(exist_ok=True)
    counts = {"agree": 0, "differs": 0, "one": 0, "unsure": 0}
    skipped = 0
    for lid, meta in index.items():
        out = D / "answers" / f"{lid}.json"
        if out.exists() and json.loads(out.read_text()).get("status") in ("in_progress", "verified"):
            skipped += 1
            continue
        a, b = load("opus", lid), load("haiku", lid)
        rows, head = merge(a, b)
        for r in rows:
            counts[r["check"]] += 1
        notes = " | ".join(f"{m}: {d['notes']}" for m, d in (("opus", a), ("haiku", b)) if d and d.get("notes"))
        out.write_text(json.dumps({
            "id": lid, "source": meta["source"], "group": meta["group"], "status": "draft",
            "drafted_by": [m for m, d in (("opus", a), ("haiku", b)) if d],
            "organization": head.get("organization", {"value": (a or b or {}).get("organization"), "check": "one"}),
            "report_date_raw": head.get("report_date_raw", {"value": (a or b or {}).get("report_date_raw"), "check": "one"}),
            "results": rows, "model_notes": notes, "reviewer": None, "reviewer_notes": "",
        }, ensure_ascii=False, indent=1), encoding="utf-8")
    total = sum(counts.values())
    print(f"rows {total}: " + ", ".join(f"{k} {v}" for k, v in counts.items()) + f" | kept {skipped} saved by a person")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
