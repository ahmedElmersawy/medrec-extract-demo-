#!/usr/bin/env python3
"""Score the Claude-plan model runs (Haiku / Sonnet / Opus) the same way the tester scores the service.

    .venv/bin/python tools/score_model_runs.py [--durations durations.json]

Input: json_results_claude/<model>/<stem>.json, one v1 JSON per document of real_data_for_test_v2 (written by
the models reading each file directly, with the service's extraction rules). Output:
json_results/_test_log_claude-<model>.jsonl, the same row format as the tester's log, so tools/results_pdf.py
can turn it into a PDF. Review flags use the service's deterministic rules (app/services/review.py) that apply
to a v1 answer. Time per file is approximate: each worker's total time divided by its number of files.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from tools.tester.app import kind_of, set_and_folder, text_accuracy  # noqa: E402

SET = "real_data_for_test_v2"
RUNS = REPO / "json_results_claude"
PLACEHOLDERS = {"", "-", "--", "—", "–", "n/a", "na", "null", "none", "nil", "."}
DOC_EXT = {".pdf", ".jpg", ".jpeg", ".png", ".heic"}


def present(v: object) -> bool:
    return isinstance(v, str) and v.strip().casefold() not in PLACEHOLDERS


def review(d: dict) -> list[str]:
    out: list[str] = []
    for lab in d.get("labs") or []:
        if present(lab.get("value")) and not present(lab.get("test_name")):
            out.append("lab_value_without_test_name")
        if present(lab.get("test_name")) and not present(lab.get("value")):
            out.append("lab_test_name_without_value")
    for med in d.get("medications") or []:
        if present(med.get("name")) and not (present(med.get("dosage")) and present(med.get("frequency"))):
            out.append("medication_missing_dosage_or_frequency")
    if d.get("handwriting_present"):
        out.append("handwriting_present")
    if d.get("document_type") == "other":
        out.append("document_type_other")
    if d.get("document_type") in ("laboratory_report", "prescription") and not (d.get("labs") or d.get("medications")):
        out.append("no_items_extracted")
    return list(dict.fromkeys(out))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--durations", help="JSON {model: {stem: seconds}} (approximate per-file times)")
    durations = json.loads(Path(ap.parse_args().durations).read_text()) if ap.parse_args().durations else {}
    files = [p for p in sorted((REPO / SET).rglob("*")) if p.is_file() and p.suffix.lower() in DOC_EXT]
    for model_dir in sorted(p for p in RUNS.iterdir() if p.is_dir() and not p.name.endswith("_pdf")):
        model = model_dir.name
        rows = []
        for src in files:
            js = model_dir / f"{src.stem}.json"
            d, err = None, None
            if js.exists():
                try:
                    d = json.loads(js.read_text(encoding="utf-8"))
                except json.JSONDecodeError:
                    err = "invalid_json"
            else:
                err = "no_answer"
            ok = d is not None and d.get("status") == "success"
            s, f = set_and_folder(src)
            rows.append({
                "when": datetime.now().isoformat(timespec="seconds"), "file": src.name,
                "file_type": src.suffix.lstrip(".").upper(), "kind": kind_of(src.name, src), "set": s, "folder": f,
                "seconds": durations.get(model, {}).get(src.stem), "http_status": 200 if ok else None, "ok": ok,
                "error_code": None if ok else err, "needs_review": bool(ok and review(d)),
                "review_reasons": review(d) if ok else [], "document_type": d.get("document_type") if d else None,
                "method": "vision_llm", "labs": len(d.get("labs") or []) if d else 0,
                "medications": len(d.get("medications") or []) if d else 0,
                "has_date": bool(d and d.get("report_date")), "has_organization": bool(d and d.get("organization")),
                "text_accuracy": text_accuracy(d.get("raw_text"), src) if ok else None,
                "model": f"Claude {model.capitalize()} (via Claude plan)"})
        out = REPO / "json_results" / f"_test_log_claude-{model}.jsonl"
        out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        okn = sum(r["ok"] for r in rows)
        acc = [r["text_accuracy"] for r in rows if r["text_accuracy"] is not None]
        print(f"{model:7s} answers {okn}/{len(rows)}  text accuracy {sum(acc) / max(1, len(acc)):.1f}%  "
              f"flagged {sum(r['needs_review'] for r in rows)}  -> {out.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
