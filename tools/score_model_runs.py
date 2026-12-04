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
from medrec.costs import image_tokens, llm_cost, text_tokens_estimate  # noqa: E402
from tools.tester.app import kind_of, set_and_folder, text_accuracy  # noqa: E402

PROMPT_TOKENS = 1500  # extraction rules + JSON schema sent with every request (estimate)
API_MODEL = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5"}

SET = "real_data_for_test_v2"
RUNS = REPO / "json_results_claude"
PLACEHOLDERS = {"", "-", "--", "—", "–", "n/a", "na", "null", "none", "nil", "."}
DOC_EXT = {".pdf", ".jpg", ".jpeg", ".png", ".heic"}


def present(v: object) -> bool:
    return isinstance(v, str) and v.strip().casefold() not in PLACEHOLDERS


def page_sizes(src: Path) -> list[tuple[int, int]]:
    """Pixel size of every page as the model saw it (PDF pages rendered at 130 dpi, HEIC/JPG/PNG as is)."""
    if src.suffix.lower() == ".pdf":
        import pymupdf
        return [(int(pg.rect.width * 130 / 72), int(pg.rect.height * 130 / 72)) for pg in pymupdf.open(src)]
    from PIL import Image
    if src.suffix.lower() == ".heic":
        import pillow_heif
        pillow_heif.register_heif_opener()
    with Image.open(src) as im:
        return [im.size]


def est_cost(model: str, src: Path, answer: dict | None) -> float | None:
    """Estimated price if this file went through the Claude API (the plan run itself is not billed per file):
    image tokens after the API's downscale (long edge <= 1568 px, <= 1.15 MP) + prompt, output = the answer."""
    if model not in API_MODEL or answer is None:
        return None
    tokens_in = PROMPT_TOKENS
    for w, h in page_sizes(src):
        k = min(1.0, 1568 / max(w, h), (1_150_000 / (w * h)) ** 0.5)
        tokens_in += image_tokens(int(w * k), int(h * k))
    tokens_out = text_tokens_estimate(json.dumps(answer, ensure_ascii=False))
    return round(llm_cost(API_MODEL[model], input_tokens=tokens_in, output_tokens=tokens_out).usd, 5)


def gemini_costs() -> dict[str, float]:
    """Estimated paid-tier price of each Gemini answer in the v2 run (it ran on the free key, so it cost $0).
    Same method as for Claude: prompt + input (1,120 tokens per page image, Gemini 3 default; or the PDF's text
    for text-layer PDFs) + output (the answer; text-layer PDFs get raw_text from the PDF, not the model)."""
    import pymupdf
    from medrec.costs import prices
    img_tok = prices()["llm"]["gemini-3.5-flash-lite"]["image_tokens_default"]
    log = {}
    for line in (REPO / "json_results" / "_test_log.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r.get("set") == SET:
            log[r["file"]] = r
    answers = {p.name.removesuffix(" (AI result).json"): p
               for p in (REPO / "photos test by claude v2 - Gemini").rglob("* (AI result).json")}
    out = {}
    for src in (p for p in (REPO / SET).rglob("*") if p.is_file() and p.suffix.lower() in DOC_EXT):
        r, ans = log.get(src.name), answers.get(src.stem)
        if not r or not r["ok"] or ans is None:
            continue
        d = json.loads(ans.read_text(encoding="utf-8"))
        if r["method"] == "pdf_text_llm":
            tin = PROMPT_TOKENS + sum(text_tokens_estimate(pg.get_text()) for pg in pymupdf.open(src))
            d = {k: v for k, v in d.items() if k != "raw_text"}
        else:
            pages = len(pymupdf.open(src)) if src.suffix.lower() == ".pdf" else 1
            tin = PROMPT_TOKENS + pages * img_tok
        tout = text_tokens_estimate(json.dumps(d, ensure_ascii=False))
        out[src.name] = round(llm_cost("gemini-3.5-flash-lite", input_tokens=tin, output_tokens=tout).usd, 5)
    return out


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
    dur = ap.parse_args().durations or RUNS / "durations_approx.json"
    durations = json.loads(Path(dur).read_text()) if Path(dur).exists() else {}
    gc = gemini_costs()
    (REPO / "json_results" / "_gemini_costs_v2.json").write_text(json.dumps(gc, indent=1), encoding="utf-8")
    print(f"gemini  est. paid-tier cost ${sum(gc.values()):.2f} for {len(gc)} answers (it ran free)")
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
                "model": f"Claude {model.capitalize()} (via Claude plan)",
                "cost_usd": est_cost(model, src, d), "cost_kind": "estimated API price"})
        out = REPO / "json_results" / f"_test_log_claude-{model}.jsonl"
        out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        okn = sum(r["ok"] for r in rows)
        acc = [r["text_accuracy"] for r in rows if r["text_accuracy"] is not None]
        print(f"{model:7s} answers {okn}/{len(rows)}  text accuracy {sum(acc) / max(1, len(acc)):.1f}%  "
              f"flagged {sum(r['needs_review'] for r in rows)}  "
              f"time {sum(r['seconds'] or 0 for r in rows) / 60:.1f} min  "
              f"est. API cost ${sum(r['cost_usd'] or 0 for r in rows):.2f}  -> {out.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
