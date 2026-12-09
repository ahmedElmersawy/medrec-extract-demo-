"""Run one model over the Layer-0 test plan (downloaded_test_data/TEST_PLAN.csv) and score it.

    # free wiring check: the "model" answers from the answer keys, so every score should be ~100 %
    uv run python -m medrec.eval.plan_run --mock-truth
    # one model, a few files per group (smoke test), then the full dev split
    uv run python -m medrec.eval.plan_run --provider anthropic --model claude-haiku-5-5 --per-group 1 --yes
    uv run python -m medrec.eval.plan_run --provider gemini --model gemini-3.8-flash --send-held --yes

Rules: dev split only (the holdout needs --allow-holdout); the 75 held documents (real names) are sent only with
--send-held (cleared 2026-12-07 for paid APIs that do not train on the data); a real run prints the estimate and
asks first. Results go to data/runs/<run_id>/ (git-ignored): predictions.jsonl, scores.json, results.md.
"""

from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import json
import re
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from medrec import REPO_ROOT
from medrec.eval.ingestion import (RUNS, CachingProvider, Settings, _part1_expected_date, aggregate, pct, plan,
                                   print_plan, run)
from medrec.eval.scoring import DocScore, ntext, score_document

DL = REPO_ROOT / "downloaded_test_data"
PLAN = DL / "TEST_PLAN.csv"
EXPECTED = DL / "test_set_v3" / "behaviour_tests" / "expected.json"
PART1_LANG = {"en": "en", "ar": "ar", "ar_en": "mixed", "mixed": "mixed"}


# ------------------------------------------------------------------------------------------ rows

def plan_rows(split: str = "dev") -> list[dict]:
    out = []
    for r in csv.DictReader(PLAN.open(encoding="utf-8")):
        if r["split"] != split:
            continue
        f = r["file"]
        out.append(dict(r, doc_id=f"{r['group']}__{Path(f).name}", dataset=r["group"], path=f,
                        source_format=r["route"], language="", handwritten="y" if r["group"] == "G04" else "n",
                        notes=r.get("note", ""), labeled="verified"))
    return out


# ------------------------------------------------------------------------------------------ answer keys

def _lit(v):  # some keys were stored as Python-literal strings
    if isinstance(v, str) and v[:1] in "[{":
        try:
            return ast.literal_eval(v)
        except (ValueError, SyntaxError):
            return v
    return v


def to_truth(row: dict) -> dict | None:
    t = _to_truth(row)
    if t and row["route"] == "several_photos_one_report":  # each photo is one page of the report: rows are page 1
        t = dict(t, results=[dict(r, page=1) for r in t.get("results", [])])
    return t


def _to_truth(row: dict) -> dict | None:
    """Any answer file of the plan -> the scorer's truth shape (+ 'recall_text' for partial text keys)."""
    tp = row["truth"]
    if tp.endswith("expected.json"):
        e = json.loads(EXPECTED.read_text(encoding="utf-8"))[Path(row["file"]).name]
        if e["expect"] == "error":
            return {"expected": {"error_code": e["error_code"]}}
        return {"expected": {"error_or_flagged": e.get("error_code")}}
    if not tp:
        return None
    d = {k: _lit(v) for k, v in json.loads((REPO_ROOT / tp).read_text(encoding="utf-8")).items()}

    if "reviewer" in d and "status" in d:  # lab labelling page answers (L001-L065)
        if d["status"] != "verified":
            return None
        date = d.get("report_date_raw")
        date = date.get("value") if isinstance(date, dict) else date
        t = {"results": [{k: r.get(k) for k in ("test_name_raw", "value_raw", "unit_raw", "ref_range_raw",
                                                 "flag_printed")} for r in d.get("results", [])],
             "medications": [], "report_date_original_expected": date,
             "scored_fields": ["labs", "report_date_original"]}
        if row["group"] == "G02":  # Egyptian lab reports; ClinOCR pages include narrative pathology pages
            t["document_type"] = "laboratory_report"
            t["scored_fields"].append("document_type")
        ct = REPO_ROOT / "data" / "external" / "clinocr" / "truth" / f"{Path(row['file']).stem}.truth.json"
        if ct.is_file():  # ClinOCR's official full transcription
            t["raw_text"] = json.loads(ct.read_text(encoding="utf-8")).get("raw_text")
            if t["raw_text"]:
                t["scored_fields"].append("raw_text")
        return t

    if "doc_type" in d and "results" in d and "scored_fields" not in d:  # part-1 generator
        return dict(d, document_type="laboratory_report", language=PART1_LANG.get(d.get("lang", "")),
                    report_date_expected=_part1_expected_date(d.get("report_date_raw"), d.get("report_date")),
                    scored_fields=["labs", "document_type", "report_date"], medications=[])

    fields = list(d.get("scored_fields") or ["labs", "medications", "document_type", "report_date"])
    t = dict(d)
    t["results"] = d.get("results") or (d.get("labs") if isinstance(d.get("labs"), list) else None) or []
    t["medications"] = d.get("medications") if isinstance(d.get("medications"), list) else []
    out = []
    for f in fields:
        if f == "labs_empty":
            t["results"], f = [], "labs"
        elif f == "medications_empty":
            t["medications"], f = [], "medications"
        elif f == "raw_text_recall":
            t["recall_text"] = d.get("raw_text_partial")
            continue
        elif f in ("no_invented_values", "expected_error", "organization"):
            continue  # no reliable per-value key (ECG, pathology); organization is not scored
        elif f == "raw_text" and row["route"] == "phone_photo" and "test_set_v3" in tp:
            continue  # the photo shows page 1 only; the text key covers every page
        out.append(f)
    if row["group"] == "G10" and d.get("raw_text"):  # Misraj: official Arabic transcription
        out.append("raw_text")
    t["scored_fields"] = sorted(set(out))
    if isinstance(t.get("document_type_ok"), str):
        t["document_type_ok"] = [t["document_type_ok"]]
    return t


def text_recall(key: str | None, got: str | None) -> float | None:
    if not key:
        return None
    want = ntext(key).split()
    have = Counter(ntext(got).split())
    hit = 0
    for w in want:
        if have[w] > 0:
            have[w] -= 1
            hit += 1
    return round(hit / len(want), 4) if want else None


# ------------------------------------------------------------------------------------------ mock-truth

def mock_fixtures(rows: list[dict]) -> Path:
    d = REPO_ROOT / "data" / "cache" / "mock_truth_plan"
    d.mkdir(parents=True, exist_ok=True)
    for row in rows:
        t = to_truth(row)
        path = REPO_ROOT / row["path"]
        if not t or "expected" in t and set(t["expected"]) & {"error_code", "error_or_flagged"} or \
                not path.is_file() or not path.stat().st_size:
            continue
        dt = t.get("document_type") or (t.get("document_type_ok") or [None])[0] or \
            ("laboratory_report" if t["results"] else "prescription" if t["medications"] else "other")
        text = t.get("raw_text") or t.get("recall_text")
        ext = {"document_type": dt, "language": t.get("language") if t.get("language") in ("ar", "en", "mixed") else None,
               "organization": t.get("organization") if isinstance(t.get("organization"), str) else None,
               "report_date_original": t.get("report_date_original_expected") or t.get("report_date_original")
               or t.get("report_date_raw"),
               "handwriting_present": False,
               "labs": [{"test_name": r.get("test_name_raw"), "value": r.get("value_raw"), "unit": r.get("unit_raw"),
                         "reference_range": r.get("ref_range_raw"), "flag": r.get("flag_printed"),
                         "page": r.get("page") or 1} for r in t["results"]],
               "medications": [{k: m.get(k) for k in ("name", "dosage", "route", "frequency", "duration",
                                                      "instructions")} | {"page": m.get("page") or 1}
                               for m in t["medications"]],
               "page_texts": [{"page": 1, "text": text}] if text else []}
        (d / f"{hashlib.sha256(path.read_bytes()).hexdigest()}.json").write_text(json.dumps(ext, ensure_ascii=False),
                                                                                 encoding="utf-8")
    return d


# ------------------------------------------------------------------------------------------ report

def report(rows, recs, scores: dict[str, DocScore], recall: dict[str, float], run_dir: Path, mode: str) -> str:
    beh = [(r, scores[r["doc_id"]]) for r in rows if r["doc_id"] in scores and scores[r["doc_id"]].expected_ok is not None]
    rc = [recall[r["doc_id"]] for r in rows if r["doc_id"] in recall]
    lines = [f"# Test-plan run: {mode} ({datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC})", "",
             f"`{run_dir.relative_to(REPO_ROOT)}` · {len(rows)} documents · "
             f"cost ${sum(r['cost_usd'] for r in recs):.3f}", "",
             "**Silent-error rate** = documents with a wrong or invented value that were NOT flagged for review.", "",
             "## By group", ""] + aggregate(rows, recs, scores, "dataset") + \
            ["", "## By how the file arrived", ""] + aggregate(rows, recs, scores, "source_format") + [""]
    if beh:
        bad = [r["doc_id"] for r, s in beh if not s.expected_ok]
        lines += ["## Refuse / flag behaviour", "", f"{len(beh) - len(bad)}/{len(beh)} as expected"
                  + (": failed " + ", ".join(f"`{b}`" for b in bad) if bad else ""), ""]
    if rc:
        lines += ["## Text found (pathology, partial keys)", "", f"mean recall {100 * sum(rc) / len(rc):.1f}% "
                  f"over {len(rc)} documents", ""]
    (run_dir / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return "\n".join(lines)


# ------------------------------------------------------------------------------------------ main

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mock-truth", action="store_true", help="answers come from the keys (wiring check, free)")
    ap.add_argument("--provider", choices=["anthropic", "openai", "gemini", "openrouter"])
    ap.add_argument("--model", help="model id for both text and vision calls")
    ap.add_argument("--groups", help="comma list, e.g. G04,G09")
    ap.add_argument("--per-group", type=int, help="first N files per group (stable order)")
    ap.add_argument("--send-held", action="store_true", help="include the held documents (real names)")
    ap.add_argument("--allow-holdout", action="store_true")
    ap.add_argument("--split", choices=["dev", "holdout"], default="dev")
    ap.add_argument("--profile", choices=["v1", "v1.1"], default="v1.1")
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    if args.split == "holdout" and not args.allow_holdout:
        print("The holdout split is locked until you approve it (pass --allow-holdout).")
        return 2
    rows = plan_rows(args.split)
    if args.groups:
        keep = {g.strip() for g in args.groups.split(",")}
        rows = [r for r in rows if r["group"] in keep]
    if not args.send_held and not args.mock_truth:
        held = sum(r["held"] == "yes" for r in rows)
        rows = [r for r in rows if r["held"] != "yes"]
        if held:
            print(f"[held] {held} documents with real names left out (pass --send-held to include them)")
    if args.per_group:
        by: dict[str, list] = {}
        for r in sorted(rows, key=lambda r: hashlib.sha256(r["doc_id"].encode()).hexdigest()):
            by.setdefault(r["group"], []).append(r)
        rows = [r for g in sorted(by) for r in by[g][:args.per_group]]
    rows = [r for r in rows if (REPO_ROOT / r["path"]).exists()]
    print(f"{len(rows)} documents: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(r['group'] for r in rows).items())))

    settings = Settings().model_copy(update={"response_profile": args.profile})
    from app.services.llm import build_provider, resolve_provider

    if args.mock_truth:
        settings = settings.model_copy(update={"llm_provider": "mock", "mock_fixtures_dir": mock_fixtures(rows)})
        mode = "mock-truth"
    else:
        if not (args.provider and args.model):
            print("--provider and --model are required for a real run (or pass --mock-truth)")
            return 2
        settings = settings.model_copy(update={"llm_provider": args.provider, "text_model": args.model,
                                               "vision_model": args.model})
        mode = f"{args.provider}-{args.model}"
        if resolve_provider(settings).fell_back_to_mock:
            print(f"No API key for {args.provider} (set it in services/ingestion/.env): stopping, nothing was sent.")
            return 2
        recs, assumptions = plan(rows, settings)
        total = print_plan(recs, assumptions)
        if args.dry_run:
            print(f"\nDry run: no API calls. Estimated ${total:.2f} (unpriced models count as $0).")
            return 0
        if not args.yes and input(f"\nEstimated ${total:.2f}. Proceed? [y/N] ").strip().lower() != "y":
            return 1
    choice = resolve_provider(settings)
    provider, choice = build_provider(settings)
    if choice.name != "mock":
        provider = CachingProvider(provider, settings)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S") + "-plan-" + re.sub(r"[^\w.-]+", "_", mode)
    run_dir = RUNS / run_id
    recs = run(rows, settings, provider, choice, run_dir, args.profile)

    scores, recall = {}, {}
    for row, rec in zip(rows, recs):
        t = to_truth(row)
        if t is None:
            continue
        if args.profile == "v1":
            t = dict(t, results=[dict(r, flag_printed=None) for r in t.get("results", [])])
        scores[row["doc_id"]] = score_document(row["doc_id"], t, rec.get("response"), error_code=rec["error_code"])
        r = text_recall(t.get("recall_text"), (rec.get("response") or {}).get("raw_text"))
        if r is not None:
            recall[row["doc_id"]] = r
    (run_dir / "scores.json").write_text(json.dumps({k: asdict(v) | {"silent_error": v.silent_error}
                                                     for k, v in scores.items()} | {"_recall": recall}, indent=1))
    print("\n" + report(rows, recs, scores, recall, run_dir, mode))
    unscored = [r["doc_id"] for r in rows if r["doc_id"] not in scores]
    if unscored:
        print(f"\nnot scored (no answer key): {len(unscored)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
