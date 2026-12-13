"""Evaluate the Feature 0 ingestion service on the datasets in data/manifest.csv.

    uv run python -m medrec.eval.ingestion --dry-run                 # plan + cost estimate, NO API calls
    uv run python -m medrec.eval.ingestion --provider mock-truth     # end-to-end wiring check, no API calls
    uv run python -m medrec.eval.ingestion --yes                     # real run (needs ANTHROPIC_API_KEY)

Make: `make eval-ingestion DRY_RUN=1`, `make eval-ingestion YES=1`, `DATASETS=... LIMIT=20 SPLIT=dev` (D34).

Rules: datasets on patient-data hold (egypt_labs, arabic_rx) are refused for real runs unless listed in
CLEARED_DATASETS; data/private needs ALLOW_PRIVATE_DATA=true; the holdout split needs --allow-holdout; a real
run prints its estimate and asks first (--yes skips the prompt). Responses are cached on disk for the eval
only (data/cache/ingestion/, never in the service).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import statistics
import sys
import time
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from medrec.consent import SWITCHES
from medrec import REPO_ROOT
from medrec.costs import image_tokens, llm_cost, text_tokens_estimate
from medrec.eval.scoring import DocScore, score_document

sys.path.insert(0, str(REPO_ROOT / "services" / "ingestion"))

from app.config import Settings  # noqa: E402
from app.errors import ServiceError  # noqa: E402
from app.services.llm.base import CallContext, ImageInput, LLMCallResult, LLMExtraction, LLMProvider, TextInput, Usage  # noqa: E402,E501

MANIFEST = REPO_ROOT / "data" / "manifest.csv"
RUNS = REPO_ROOT / "data" / "runs"
SUBSET = REPO_ROOT / "data" / "test_subset" / "subset_manifest.csv"
CACHE = REPO_ROOT / "data" / "cache" / "ingestion"
HELD = {"egypt_labs", "arabic_rx"}  # patient-data check pending (D54/D93)
REDISTRIBUTABLE = {"synthetic", "synthetic_f0", "clinocr"}  # may appear with content in committed reports (D52)
CORE_LIMITED = {"egypt_labs", "arabic_rx", "clinocr", "clinocr_templates"}
DEFAULT_DATASETS = ["synthetic", "synthetic_f0", "clinocr", "clinocr_templates", "crelio_ar_sample",
                    "bh_moh_vacc_cert", "sa_moh_lung_protocol_neg", "egypt_labs", "arabic_rx", "private"]
TYPE_MAP = {"lab": "laboratory_report", "prescription": "prescription", "radiology": "radiology_report",
            "discharge": "discharge_summary", "vaccination": "other", "form": "other", "other": "other"}
PROMPT_VERSION = "f0-prompt-1"


# ------------------------------------------------------------------------------------------ truth

def _part1_expected_date(raw: str | None, iso: str | None) -> str | None:
    """Expected public report_date for part-1 truth, from the printed FORMAT (independent of the service)."""
    if not raw:
        return None
    s = raw.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return iso
    m = re.fullmatch(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", s)
    if m:
        return iso if int(m[1]) > 12 else None
    return iso if re.search(r"[A-Za-z]{3}", s) else None


def load_truth(row: dict) -> dict | None:
    if not row.get("truth"):
        return None
    t = json.loads((REPO_ROOT / row["truth"]).read_text(encoding="utf-8"))
    if row["dataset"] == "synthetic":  # part-1 format -> shared fields
        t = dict(t)
        t["document_type"] = TYPE_MAP[row["doc_type"]]
        t["language"] = row["language"]
        t["report_date_expected"] = _part1_expected_date(t.get("report_date_raw"), t.get("report_date"))
        t["scored_fields"] = ["labs", "document_type", "report_date"]
        t.setdefault("medications", [])
    return t


# ------------------------------------------------------------------------------------------ providers

class CachingProvider(LLMProvider):
    """Eval-only disk cache keyed by (provider, model, prompt version, effort, input, raw-text flag)."""

    def __init__(self, inner: LLMProvider, settings: Settings) -> None:
        self.inner, self.settings = inner, settings
        self.name, self.text_model, self.vision_model = inner.name, inner.text_model, inner.vision_model
        self.hits = 0
        self.profile = "v1.1"

    def _key(self, kind: str, model: str, payload: bytes, raw: bool) -> Path:
        effort = self.settings.text_effort if kind == "text" else self.settings.vision_effort
        h = hashlib.sha256(f"{self.name}|{model}|{PROMPT_VERSION}|{effort}|{raw}|{kind}|{self.profile}|".encode()
                           + payload)
        return CACHE / f"{h.hexdigest()}.json"

    def _cached(self, path: Path, call) -> LLMCallResult:  # noqa: ANN001
        if path.exists():
            d = json.loads(path.read_text(encoding="utf-8"))
            self.hits += 1
            return LLMCallResult(LLMExtraction.model_validate(d["extraction"]), Usage(**d["usage"]), d["retried"],
                                 d["latency_ms"])
        res = call()
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"extraction": res.extraction.model_dump(), "usage": asdict(res.usage),
                                    "retried": res.retried, "latency_ms": res.latency_ms}, ensure_ascii=False))
        return res

    def extract_from_text(self, inp: TextInput, ctx: CallContext) -> LLMCallResult:
        self.profile = ctx.profile
        payload = json.dumps(inp.pages, ensure_ascii=False).encode()
        return self._cached(self._key("text", self.text_model, payload, False),
                            lambda: self.inner.extract_from_text(inp, ctx))

    def extract_from_images(self, inp: ImageInput, ctx: CallContext) -> LLMCallResult:
        self.profile = ctx.profile
        payload = b"".join(str(p).encode() + hashlib.sha256(b).digest() for p, b, _ in inp.pages)
        return self._cached(self._key("vision", self.vision_model, payload, ctx.include_raw_text),
                            lambda: self.inner.extract_from_images(inp, ctx))


def mock_truth_fixtures(rows: list[dict]) -> Path:
    """Fixtures for the mock provider built FROM the truth: a wiring check of pipeline + scorer (~100 %)."""
    d = REPO_ROOT / "data" / "cache" / "mock_truth"
    d.mkdir(parents=True, exist_ok=True)
    for row in rows:
        t = load_truth(row)
        path = REPO_ROOT / row["path"]
        if t is None or not path.exists() or path.stat().st_size == 0:
            continue
        ext = {"document_type": t.get("document_type") or "other", "language": t.get("language") if
               t.get("language") in ("ar", "en", "mixed") else None, "organization": t.get("organization"),
               "report_date_original": t.get("report_date_original") or t.get("report_date_raw"),
               "handwriting_present": bool(t.get("handwritten")),
               "labs": [{"test_name": r.get("test_name_raw"), "value": r.get("value_raw"), "unit": r.get("unit_raw"),
                         "reference_range": r.get("ref_range_raw"), "flag": r.get("flag_printed"),
                         "page": r.get("page") or 1} for r in t.get("results", [])],
               "medications": [{k: m.get(k) for k in ("name", "dosage", "route", "frequency", "duration",
                                                      "instructions")} | {"page": m.get("page") or 1}
                               for m in t.get("medications", [])],
               "page_texts": [{"page": 1, "text": t["raw_text"]}] if t.get("raw_text") else []}
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        (d / f"{sha}.json").write_text(json.dumps(ext, ensure_ascii=False), encoding="utf-8")
    return d


# ------------------------------------------------------------------------------------------ selection

def load_manifest() -> list[dict]:
    with MANIFEST.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def subset_rows() -> list[dict]:
    """The stratified test subset (make subset): every row runs; held datasets still follow the hold rules."""
    with SUBSET.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["split"] = "dev"
        r["notes"] = r.get("case", "")
        r["group_id"] = r["doc_id"]
    return rows


def private_rows() -> list[dict]:
    rows = []
    for tp in sorted((REPO_ROOT / "data" / "private").glob("*.truth.json")):
        t = json.loads(tp.read_text(encoding="utf-8"))
        f = tp.parent / t.get("file", "")
        if f.is_file():
            rows.append(dict(doc_id=f"private_{t['document_id']}", dataset="private", path=str(f.relative_to(REPO_ROOT)),
                             doc_type="other", source_format=t.get("source_format", "other"),
                             language=t.get("language", "other"), hijri="y" if t.get("hijri") else "n",
                             handwritten="y" if t.get("handwritten") else "n", pages=t.get("page_count", 1),
                             labeled={"todo": "n"}.get(t.get("status", "n"), t.get("status", "n")), split="dev",
                             licence="own", eval_only="y", group_id=t["document_id"],
                             truth=str(tp.relative_to(REPO_ROOT)), real_patient_docs="yes", notes="private"))
    return rows


def select(rows: list[dict], datasets: list[str], limit: int, split: str) -> list[dict]:
    out = []
    for ds in datasets:
        pool = sorted((r for r in rows if r["dataset"] == ds and r["split"] == split),
                      key=lambda r: hashlib.sha256(f"20261202:{r['doc_id']}".encode()).hexdigest())
        out += pool[:limit] if ds in CORE_LIMITED else pool
    return out


def parse_datasets(spec: str | None) -> list[str]:
    if not spec:
        return list(DEFAULT_DATASETS)
    return [d.strip() for d in spec.split(",") if d.strip()]


# ------------------------------------------------------------------------------------------ dry run

def plan(rows: list[dict], settings: Settings) -> tuple[list[dict], dict]:
    from app.services import filetype
    from app.services.extractor import _read
    from app.services.llm.prompt import SYSTEM_PROMPT, schema_json

    sys_tokens = text_tokens_estimate(SYSTEM_PROMPT + schema_json())
    text_model = settings.text_model or "claude-haiku-5-5"
    vision_model = settings.vision_model or "claude-sonnet-5-5"
    out = []
    for row in rows:
        data = (REPO_ROOT / row["path"]).read_bytes()
        rec = {"doc_id": row["doc_id"], "dataset": row["dataset"], "routes": [], "error": None, "usd": 0.0,
               "in_tok": 0, "out_tok": 0, "calls": 0}
        try:
            det = filetype.detect(data, max_bytes=settings.max_file_bytes, max_pages=settings.max_pages,
                                  max_megapixels=settings.max_image_megapixels)
            routes, text_pages, images, _ = _read(data, det, settings, [], [])
        except ServiceError as e:
            rec["error"] = e.error_code
            out.append(rec)
            continue
        t = load_truth(row)
        n_items = len((t or {}).get("results", [])) + len((t or {}).get("medications", []))
        per_page = n_items / max(1, len(routes)) if t and n_items else 20
        rec["routes"] = [f"{r.page}:{r.branch}:{r.reason}" for r in routes]
        if text_pages:
            tin = sys_tokens + sum(text_tokens_estimate(x) for _, x in text_pages) + 60
            tout = 200 + int(40 * per_page * len(text_pages)) + 400  # JSON + low-effort thinking
            c = llm_cost(text_model, input_tokens=tin, output_tokens=tout)
            rec["usd"] += c.usd
            rec["in_tok"] += tin
            rec["out_tok"] += tout
            rec["calls"] += 1
        for i in range(0, len(images), settings.vision_batch_pages):
            batch = images[i:i + settings.vision_batch_pages]
            img_tok = 0
            for _, b, _ in batch:
                from PIL import Image
                import io

                with Image.open(io.BytesIO(b)) as im:
                    img_tok += image_tokens(*im.size)
            vin = sys_tokens + img_tok + 120
            vout = 200 + int(40 * per_page * len(batch)) + (650 * len(batch) if settings.include_raw_text else 0) + 1500
            c = llm_cost(vision_model, input_tokens=vin, output_tokens=vout)
            rec["usd"] += c.usd
            rec["in_tok"] += vin
            rec["out_tok"] += vout
            rec["calls"] += 1
        rec["usd"] *= 1.05  # validation retries
        out.append(rec)
    assumptions = {"system+schema tokens": sys_tokens, "text model": text_model, "vision model": vision_model,
                   "output per item": "40 tokens", "raw_text per vision page": "650 tokens" if settings.include_raw_text
                   else "off", "thinking per call": "text 400 / vision 1500 tokens", "retry overhead": "+5 %",
                   "image tokens": "ceil(w/28)*ceil(h/28) at the capped render size"}
    return out, assumptions


def print_plan(recs: list[dict], assumptions: dict) -> float:
    by: dict[str, dict] = defaultdict(lambda: Counter())
    for r in recs:
        b = by[r["dataset"]]
        b["docs"] += 1
        b["errors"] += r["error"] is not None
        b["pages"] += len(r["routes"])
        for rt in r["routes"]:
            b[rt.split(":")[1]] += 1
        b["calls"] += r["calls"]
        b["usd"] += r["usd"]
    print(f"{'dataset':28s} {'docs':>5s} {'pages':>6s} {'text':>5s} {'vision':>6s} {'skip':>5s} {'calls':>6s} "
          f"{'reject':>6s} {'est. USD':>9s}")
    total = 0.0
    for ds, b in sorted(by.items()):
        text = b["pdf_text"] + b["docx_text"]
        print(f"{ds:28s} {b['docs']:5d} {b['pages']:6d} {text:5d} {b['vision']:6d} {b['skipped']:5d} "
              f"{b['calls']:6d} {b['errors']:6d} {b['usd']:9.2f}")
        total += b["usd"]
    print(f"{'TOTAL':28s} {sum(b['docs'] for b in by.values()):5d} {sum(b['pages'] for b in by.values()):6d} "
          f"{'':5s} {'':6s} {'':5s} {sum(b['calls'] for b in by.values()):6d} {'':6s} {total:9.2f}")
    print("\nEstimate assumptions (measured cost replaces this after a real run):")
    for k, v in assumptions.items():
        print(f"  - {k}: {v}")
    return total


# ------------------------------------------------------------------------------------------ real / mock run

def run(rows: list[dict], settings: Settings, provider: LLMProvider, choice, run_dir: Path,  # noqa: ANN001
        profile: str = "v1.1") -> list[dict]:
    from app.pipeline import run_pipeline

    run_dir.mkdir(parents=True, exist_ok=True)
    out = []
    with (run_dir / "predictions.jsonl").open("w", encoding="utf-8") as f:
        for row in rows:
            data = (REPO_ROOT / row["path"]).read_bytes()
            t0 = time.perf_counter()
            rec: dict = {"doc_id": row["doc_id"], "dataset": row["dataset"], "timings_ms": {}, "page_images": [],
                         "http_status": 200, "provider": getattr(provider, "name", "")}
            try:
                resp, internal = run_pipeline(data, settings=settings, provider=provider, choice=choice,
                                              request_id=row["doc_id"], document_id=row["doc_id"], include_raw_text=None,
                                              profile=profile,
                                              consent=frozenset(SWITCHES))  # team test data, not a patient's
                rec["response"] = resp.model_dump(mode="json")
                rec["calls"] = [asdict(c) for c in internal.calls]
                rec["route_signals"] = [{"page": r.page, **r.signals} for r in internal.routes]
                rec["timings_ms"], rec["page_images"] = internal.timings_ms, internal.page_images
                rec["error_code"] = None
            except ServiceError as e:
                rec["response"], rec["calls"], rec["error_code"] = None, [], e.error_code
                rec["http_status"] = e.http_status
            rec["latency_ms"] = round((time.perf_counter() - t0) * 1000, 1)
            rec["pages"] = len(rec["response"]["routes"]) if rec["response"] else 0
            cost = 0.0
            unpriced = set()
            for c in rec["calls"]:
                k = llm_cost(c["model"], input_tokens=c["input_tokens"], output_tokens=c["output_tokens"],
                             cache_read_tokens=c["cache_read_tokens"], cache_write_tokens=c["cache_write_tokens"])
                cost += k.usd
                if not k.priced and c["model"] != "mock":
                    unpriced.add(c["model"])
            rec["cost_usd"], rec["unpriced_models"] = round(cost, 6), sorted(unpriced)
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            out.append(rec)
            print(f"  {row['doc_id'][:44]:44s} {'ERR ' + rec['error_code'] if rec['error_code'] else 'ok':28s} "
                  f"{rec['latency_ms']:8.0f} ms  ${rec['cost_usd']:.4f}")
    return out


def write_trace(run_dir: Path, run_id: str, rows: list[dict], recs: list[dict], scores: dict) -> None:
    """trace.jsonl (one row per document) + calls.jsonl (one row per LLM call). IDs, numbers and codes only:
    no document text and no extracted values. Token counts are the providers' real usage fields."""
    with (run_dir / "trace.jsonl").open("w", encoding="utf-8") as tf, \
            (run_dir / "calls.jsonl").open("w", encoding="utf-8") as cf:
        for row, rec in zip(rows, recs):
            resp = rec.get("response") or {}
            calls = rec.get("calls", [])
            s = scores.get(row["doc_id"])
            tf.write(json.dumps({
                "run_id": run_id, "doc_id": row["doc_id"], "dataset": row["dataset"],
                "source_format": row["source_format"], "language": row["language"], "doc_type": row["doc_type"],
                "handwritten": row["handwritten"], "held": row.get("held", "n"), "case": row.get("notes", ""),
                "file_bytes": (REPO_ROOT / row["path"]).stat().st_size, "pages": rec["pages"],
                "page_images": rec["page_images"], "image_bytes_sent": sum(p["image_bytes"] for p in rec["page_images"]),
                "routes": [{"page": r["page"], "branch": r["branch"], "reason": r["reason"]} for r in resp.get("routes", [])],
                "timings_ms": rec["timings_ms"], "latency_ms": rec["latency_ms"],
                "llm_calls": len(calls), "retries": sum(c.get("retries", 0) for c in calls),
                "models_requested": sorted({c.get("model_requested") or c["model"] for c in calls}),
                "models_answered": sorted({c["model"] for c in calls}),
                "tokens": {"input": sum(c["input_tokens"] for c in calls), "output": sum(c["output_tokens"] for c in calls),
                           "cache_read": sum(c["cache_read_tokens"] for c in calls),
                           "cache_write": sum(c["cache_write_tokens"] for c in calls),
                           "thinking": (sum(c["thinking_tokens"] for c in calls if c.get("thinking_tokens") is not None)
                                        if any(c.get("thinking_tokens") is not None for c in calls) else None)},
                "image_tokens": None,  # not reported separately by the providers' usage fields
                "cost_usd": rec["cost_usd"], "unpriced_models": rec["unpriced_models"],
                "http_status": rec["http_status"], "error_code": rec["error_code"], "valid_json": bool(resp),
                "needs_review": resp.get("needs_review"), "review_reasons": resp.get("review_reasons", []),
                "scored": s is not None,
                "scores": (asdict(s) | {"silent_error": s.silent_error}) if s is not None else None,
            }, ensure_ascii=False) + "\n")
            for i, c in enumerate(calls):
                cf.write(json.dumps({
                    "run_id": run_id, "doc_id": row["doc_id"], "call": i, "provider": rec.get("provider"),
                    "branch": c["branch"], "model_requested": c.get("model_requested") or c["model"],
                    "model": c["model"], "batch_pages": c["pages"], "input_tokens": c["input_tokens"],
                    "output_tokens": c["output_tokens"], "cache_read_tokens": c["cache_read_tokens"],
                    "cache_write_tokens": c["cache_write_tokens"], "thinking_tokens": c.get("thinking_tokens"),
                    "latency_ms": round(c["latency_ms"], 1), "ttft_ms": c.get("ttft_ms"),
                    "retries": c.get("retries", 0), "stop_reason": c.get("stop_reason"),
                }) + "\n")


def pct(n: float, d: float) -> str:
    return f"{100 * n / d:.1f}%" if d else "—"


def aggregate(rows: list[dict], recs: list[dict], scores: dict[str, DocScore], key: str) -> list[str]:
    groups: dict[str, list[tuple[dict, dict, DocScore | None]]] = defaultdict(list)
    for row, rec in zip(rows, recs):
        groups[row[key]].append((row, rec, scores.get(row["doc_id"])))
    head = ("| " + key + " | docs | scored | **silent-error rate** | silent wrong values / 100 | test name | value | unit"
            " | range | flag | med name | dosage | frequency | doc type | report date | valid JSON | review rate"
            " | routes (text/vision/skip) | p50 / p95 ms per page | USD per page | raw-text CER |")
    lines = [head, "|" + "---|" * (head.count("|") - 1)]
    for g in sorted(groups):
        items = groups[g]
        sc = [s for _, _, s in items if s is not None and (s.labs_truth + s.meds_truth > 0 or
                                                           s.doc_type_ok is not None or s.raw_text_cer is not None)]
        answered = [rec for _, rec, _ in items if rec.get("response")]
        attempted = [rec for row, rec, _ in items if "negative" not in row.get("notes", "")]
        answered_attempted = [rec for row, rec, _ in items if "negative" not in row.get("notes", "") and rec.get("response")]
        lt = sum(s.labs_truth for s in sc)
        mt = sum(s.meds_truth for s in sc)
        silent_vals = sum(s.wrong_values for s in sc if s.silent_error)
        routes = Counter(r["branch"] for rec in answered for r in rec["response"]["routes"])
        per_page = [rec["latency_ms"] / max(1, rec["pages"]) for rec in answered]
        p50 = statistics.median(per_page) if per_page else 0
        p95 = sorted(per_page)[max(0, int(round(0.95 * len(per_page))) - 1)] if per_page else 0
        pages = sum(rec["pages"] for rec in answered)
        cost = sum(rec["cost_usd"] for rec in answered)
        dt = [s.doc_type_ok for s in sc if s.doc_type_ok is not None]
        rd = [s.report_date_ok for s in sc if s.report_date_ok is not None]
        cer = [s.raw_text_cer for s in sc if s.raw_text_cer is not None]
        silent_per_100 = f"{100 * silent_vals / (lt + mt):.1f}" if lt + mt else "—"
        lines.append(f"| {g} | {len(items)} | {len(sc)} | **{pct(sum(s.silent_error for s in sc), len(sc))}** | "
                     f"{silent_per_100} | ")
        lines[-1] += (
            f"{pct(sum(s.lab_name_ok for s in sc), lt)} | {pct(sum(s.lab_value_ok for s in sc), lt)} | "
            f"{pct(sum(s.lab_unit_ok for s in sc), lt)} | {pct(sum(s.lab_range_ok for s in sc), lt)} | "
            f"{pct(sum(s.lab_flag_ok for s in sc), lt)} | {pct(sum(s.meds_matched for s in sc), mt)} | "
            f"{pct(sum(s.med_dosage_ok for s in sc), mt)} | {pct(sum(s.med_frequency_ok for s in sc), mt)} | "
            f"{pct(sum(dt), len(dt))} | {pct(sum(rd), len(rd))} | {pct(len(answered_attempted), len(attempted))} | "
            f"{pct(sum(1 for rec in answered if rec['response']['needs_review']), len(answered))} | "
            f"{routes['pdf_text'] + routes['docx_text']}/{routes['vision']}/{routes['skipped']} | "
            f"{p50:.0f} / {p95:.0f} | {('%.4f' % (cost / pages)) if pages else '—'} | "
            f"{('%.3f' % statistics.mean(cer)) if cer else '—'} |")
    return lines


def write_reports(rows, recs, scores, run_dir: Path, mode: str) -> None:  # noqa: ANN001
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    banner = {"mock-truth": "**MOCK-TRUTH WIRING CHECK — the provider answered from the truth files. These numbers "
                            "test the pipeline and the scorer, they are NOT model results.**",
              "mock": "**MOCK PROVIDER (no API key) — NOT model results.**"}.get(mode, f"Real run, provider `{mode}`.")
    negatives = [(row, scores[row["doc_id"]]) for row in rows if scores.get(row["doc_id"]) and
                 scores[row["doc_id"]].expected_ok is not None]
    lines = [f"# Ingestion evaluation — {stamp}", "", banner, "",
             f"Run directory: `{run_dir.relative_to(REPO_ROOT)}` · documents: {len(rows)} · "
             f"headline: **silent-error rate** = share of scored documents with a wrong or invented value that was "
             f"NOT flagged for review.", ""]
    for key in ("dataset", "source_format", "language", "handwritten"):
        lines += [f"## By {key}", ""] + aggregate(rows, recs, scores, key) + [""]
    if negatives:
        lines += ["## Expected behaviour (negatives, mixed/broken routing)", "",
                  f"{sum(s.expected_ok for _, s in negatives)}/{len(negatives)} as expected: " +
                  ", ".join(f"`{r['doc_id']}`" for r, s in negatives if not s.expected_ok) or "all", ""]
    (run_dir / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (REPO_ROOT / "reports" / "ingestion_results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    worst = sorted((s for s in scores.values()), key=lambda s: -s.badness)[:20]
    by_id = {row["doc_id"]: (row, rec) for row, rec in zip(rows, recs)}
    full = [f"# Ingestion failures — 20 worst documents ({stamp})", "", banner, ""]
    public = list(full)
    thumbs = run_dir / "thumbs"
    thumbs.mkdir(exist_ok=True)
    for s in worst:
        row, rec = by_id[s.doc_id]
        thumb = thumbs / f"{s.doc_id}.png"
        _thumbnail(REPO_ROOT / row["path"], thumb)
        t = load_truth(row) or {}
        expected = {"document_type": t.get("document_type"), "report_date": t.get("report_date_expected"),
                    "labs": [{k: r.get(k) for k in ("test_name_raw", "value_raw", "unit_raw", "ref_range_raw",
                                                     "flag_printed", "page")} for r in t.get("results", [])],
                    "medications": t.get("medications", []), "expected": t.get("expected")}
        actual = rec.get("response") or {"error_code": rec.get("error_code")}
        actual = {k: v for k, v in actual.items() if k != "raw_text"}
        head = (f"## `{s.doc_id}` ({row['dataset']}, {row['source_format']}, {row['language']})", "",
                f"silent error: **{s.silent_error}** · wrong/invented values: {s.wrong_values} · "
                f"labs matched {s.labs_matched}/{s.labs_truth} (+{s.labs_extra} extra) · meds matched "
                f"{s.meds_matched}/{s.meds_truth} · needs_review: {s.needs_review} · error: {s.error_code}", "",
                f"Thumbnail: `{thumb.relative_to(REPO_ROOT)}`", "")
        body = ["<details><summary>expected vs actual JSON</summary>", "", "```json",
                json.dumps({"expected": expected, "actual": actual}, ensure_ascii=False, indent=1)[:6000], "```",
                "", "</details>", ""]
        full += [*head, *body]
        public += [*head, *(body if row["dataset"] in REDISTRIBUTABLE else
                            ["_Content omitted here (not redistributable / real data); see the run directory._", ""])]
    (run_dir / "ingestion_failures.md").write_text("\n".join(full) + "\n", encoding="utf-8")
    (REPO_ROOT / "reports" / "ingestion_failures.md").write_text("\n".join(public) + "\n", encoding="utf-8")


def _thumbnail(path: Path, out: Path) -> None:
    try:
        from PIL import Image
        from pillow_heif import register_heif_opener

        register_heif_opener()
        if path.suffix.lower() == ".pdf":
            import pymupdf

            doc = pymupdf.open(path)
            if doc.needs_pass or not doc.page_count:
                return
            doc[0].get_pixmap(dpi=40).save(out)
        elif path.suffix.lower() in (".jpg", ".jpeg", ".png", ".heic"):
            with Image.open(path) as im:
                im = im.convert("RGB")
                im.thumbnail((300, 420))
                im.save(out)
    except Exception:
        pass


# ------------------------------------------------------------------------------------------ main

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--datasets", help=f"comma list (default: {','.join(DEFAULT_DATASETS)}; held ones are skipped "
                                       "for real runs unless in CLEARED_DATASETS)")
    ap.add_argument("--limit-per-dataset", type=int, default=20, help="applies to the core datasets")
    ap.add_argument("--split", choices=["dev", "holdout"], default="dev")
    ap.add_argument("--allow-holdout", action="store_true", help="required to touch the holdout split")
    ap.add_argument("--dry-run", action="store_true", help="plan + cost estimate; no API calls")
    ap.add_argument("--provider", choices=["auto", "mock-truth"], default="auto",
                    help="auto = LLM_PROVIDER from env (mock if no key); mock-truth = answers from the truth files")
    ap.add_argument("--yes", action="store_true", help="skip the confirmation prompt of a real run")
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--profile", choices=["v1", "v1.1"], help="JSON the model is asked for (default RESPONSE_PROFILE)")
    ap.add_argument("--subset", action="store_true", help="run the stratified test subset (data/test_subset/)")
    args = ap.parse_args(argv)

    if args.split == "holdout" and not args.allow_holdout:
        print("The holdout split is locked until you approve it (pass --allow-holdout).")
        return 2
    settings = Settings()
    datasets = parse_datasets(args.datasets)
    if args.subset:
        if not SUBSET.exists():
            print("No subset yet: run `make subset` first.")
            return 1
        rows = subset_rows()
        if not args.datasets:
            datasets = sorted({r["dataset"] for r in rows})
    else:
        rows = load_manifest() + (private_rows() if "private" in datasets else [])
    from app.services.llm import build_provider, resolve_provider

    choice = resolve_provider(settings)
    real = not args.dry_run and args.provider == "auto" and choice.name != "mock"
    if args.provider == "auto":  # a dry run estimates exactly what the real run would send
        cleared = {d.strip() for d in os.environ.get("CLEARED_DATASETS", "").split(",") if d.strip()}
        for ds in sorted(HELD & set(datasets) - cleared):
            print(f"[hold] {ds}: excluded from real runs until its patient-data check is cleared "
                  f"(add it to CLEARED_DATASETS)")
        datasets = [d for d in datasets if d not in HELD or d in cleared]
        allow_private = os.environ.get("ALLOW_PRIVATE_DATA", "").lower() in ("1", "true", "yes") or \
            os.environ.get("MEDREC_ALLOW_PRIVATE_TO_PROVIDERS", "") == "1"
        if "private" in datasets and not allow_private:
            print("[hold] private: ALLOW_PRIVATE_DATA is not set; data/private is never sent to a provider")
            datasets = [d for d in datasets if d != "private"]
    sel = [r for r in rows if r["dataset"] in datasets] if args.subset else \
        select(rows, datasets, args.limit_per_dataset, args.split)
    if not sel:
        print("nothing selected")
        return 1
    print(f"{len(sel)} documents selected ({args.split} split): "
          + ", ".join(f"{k} {v}" for k, v in Counter(r['dataset'] for r in sel).items()))

    if args.dry_run or real:
        recs, assumptions = plan(sel, settings)
        print(f"\nPlanned routes and ESTIMATED cost (models: text {settings.text_model or 'claude-haiku-5-5'}, "
              f"vision {settings.vision_model or 'claude-sonnet-5-5'}):\n")
        total = print_plan(recs, assumptions)
        if args.dry_run:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
            RUNS.mkdir(parents=True, exist_ok=True)
            (RUNS / f"dryrun-{stamp}.json").write_text(json.dumps({"estimate_usd": total, "docs": recs,
                                                                    "assumptions": assumptions}, indent=1))
            print(f"\nDry run: no API calls made. Estimated total ${total:.2f}.")
            return 0
        if not args.yes:
            if input(f"\nThis real run is estimated at ${total:.2f}. Proceed? [y/N] ").strip().lower() != "y":
                print("aborted")
                return 1

    if args.provider == "mock-truth":
        settings = settings.model_copy(update={"llm_provider": "mock", "mock_fixtures_dir": mock_truth_fixtures(sel)})
        choice = resolve_provider(settings)
        mode = "mock-truth"
    else:
        mode = choice.name if choice.name != "mock" else "mock"
    provider, choice = build_provider(settings)
    if choice.name != "mock" and not args.no_cache:
        provider = CachingProvider(provider, settings)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S") + f"-{mode}-{args.profile or settings.response_profile}"
    run_dir = RUNS / run_id
    profile = args.profile or settings.response_profile
    print(f"profile: {profile}")
    recs = run(sel, settings, provider, choice, run_dir, profile)
    scores = {}
    for row, rec in zip(sel, recs):
        t = load_truth(row)
        if t is not None and row["labeled"] == "verified":
            if profile == "v1":  # v1 returns no printed flag: score it as not applicable
                t = dict(t, results=[dict(r, flag_printed=None) for r in t.get("results", [])])
            scores[row["doc_id"]] = score_document(row["doc_id"], t, rec.get("response"), error_code=rec["error_code"])
    (run_dir / "scores.json").write_text(json.dumps({k: asdict(v) | {"silent_error": v.silent_error}
                                                     for k, v in scores.items()}, indent=1))
    write_reports(sel, recs, scores, run_dir, mode)
    write_trace(run_dir, run_id, sel, recs, scores)
    print(f"trace: {(run_dir / 'trace.jsonl').relative_to(REPO_ROOT)} · calls: {(run_dir / 'calls.jsonl').relative_to(REPO_ROOT)}")
    unpriced = sorted({m for r in recs for m in r["unpriced_models"]})
    print(f"\nwrote {run_dir.relative_to(REPO_ROOT)}/ and reports/ingestion_results.md, reports/ingestion_failures.md")
    if unpriced:
        print(f"WARNING: models without a price in config/prices.yaml (cost excluded): {unpriced}")
    if isinstance(provider, CachingProvider):
        print(f"cache hits: {provider.hits}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
