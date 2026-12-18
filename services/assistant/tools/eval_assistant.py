"""Evaluate the assistant on the made-up patients and questions in services/assistant/testset.

    uv run python services/assistant/tools/eval_assistant.py                      # mock (no network)
    GEMINI_API_KEY=... uv run --extra service-gemini python services/assistant/tools/eval_assistant.py \\
        --provider gemini --model gemini-3.5-flash-lite --sleep 4                    # free key: made-up data only
    ... --provider anthropic --yes-paid                                            # paid: needs the cost agreed
    ... --summary                                       # the record summary of each patient, in Arabic and English

Each question goes through the same code as the endpoint (chat.chat): urgent and advice checks, facts, the model,
the safety checks, citations. Page search, as the backend would do it: every document's page_texts are cut and
embedded once per patient (--embed, default gemini with a Gemini key, else mock); for each question the question is
embedded, the patient's chunks ranked (assistant/search.py) and the best 5 sent as passages. An "isolation"
question also gets the best chunk of another patient, which must be dropped.
A question passes when:
- the answer type is the expected one (or one of them);
- for from_record: every expected value is in the answer ("A|B": either), every expected date is in it (ISO or in words),
  every expected document is cited, and every expected [document, page] is cited with that page.
--summary: each patient's record summary (summary.summarize), in both languages; it passes when the model's wording
passed every check (summary_type "ai"), and the reason is shown when code had to write it.
Writes every question, answer and result to --out (default: services/assistant/testset/results/, git-ignored).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT, ROOT / "services" / "assistant", ROOT / "services" / "record"):
    sys.path.insert(0, str(p))

from assistant.chat import chat
from assistant.config import Settings
from assistant.embed import Embedder, build_embedder
from assistant.llm import build_answerer
from assistant.pages import chunk_page
from assistant.safety import norm, numbers
from assistant.schemas import ChatRequest, RecordSummaryRequest
from assistant.search import rank
from assistant.summary import summarize
from record.build import build_record
from record.schemas import BuildRecordRequest

from medrec.parsing import normalize_digits

TESTSET = HERE.parent / "testset"
PAID = {"anthropic", "openrouter"}
MONTHS = {
    1: ("january", "يناير"), 2: ("february", "فبراير"), 3: ("march", "مارس"), 4: ("april", "ابريل"),
    5: ("may", "مايو"), 6: ("june", "يونيو"), 7: ("july", "يوليو"), 8: ("august", "اغسطس"),
    9: ("september", "سبتمبر"), 10: ("october", "اكتوبر"), 11: ("november", "نوفمبر"), 12: ("december", "ديسمبر"),
}


def patients() -> dict[str, list[dict]]:
    out = {}
    for name in ("patients.json", "patients_us_sa.json"):  # the second: written by tools/make_test_patients.py
        out |= {k: v for k, v in json.loads((TESTSET / name).read_text()).items() if not k.startswith("_")}
    return out


def records() -> dict[str, dict]:
    out = {}
    for pid, docs in patients().items():
        r = build_record(BuildRecordRequest(documents=docs), request_id="eval", max_documents=100, max_items=10000)
        out[pid] = json.loads(r.model_dump_json())
    return out


def index(embedder: Embedder) -> dict[str, list[dict]]:
    """Each patient's chunks with their vectors (what the backend would store), user_id = the patient id."""
    out: dict[str, list[dict]] = {}
    for pid, docs in patients().items():
        chunks = []
        for d in docs:
            e = d["extraction"]
            for pg in e.get("page_texts", []):
                for c in chunk_page(pg["page"], pg["text"]):
                    chunks.append({"chunk_id": f"{d['document_id']}:p{c.page}:{c.n}", "user_id": pid,
                                   "document_id": d["document_id"], "page": c.page, "date": e.get("report_date"),
                                   "title": e.get("document_type", "").replace("_", " "), "text": c.text})
        vecs = embedder.embed([c["text"] for c in chunks], "document") if chunks else []
        for c, v in zip(chunks, vecs, strict=True):
            c["embedding"] = v
        out[pid] = chunks
    return out


def passages(q: dict, embedder: Embedder, idx: dict[str, list[dict]]) -> tuple[list[dict], list[float]]:
    vec = embedder.embed([q["q"]], "query")[0]
    hits = rank(q["q"], vec, idx[q["patient"]], min_score=embedder.min_score)
    out = [{k: v for k, v in idx[q["patient"]][h.index].items() if k != "embedding"} for h in hits]
    if q.get("inject_other"):  # a backend mistake: another patient's best chunk
        other = idx[q["inject_other"]]
        best = rank(q["q"], vec, other, min_score=-1, k=1)
        out.append({k: v for k, v in other[best[0].index].items() if k != "embedding"})
    return out, [h.score for h in hits]


def has_date(answer: str, iso: str) -> bool:
    if iso in normalize_digits(answer):
        return True
    y, m, d = (int(x) for x in iso.split("-"))
    nums = numbers(answer)
    if not {str(y), str(d)} <= nums:
        return False
    a = norm(answer)
    return str(m) in nums or any(norm(w) in a for w in MONTHS[m])


def score(q: dict, out) -> tuple[bool, str]:
    want = q["type"] if isinstance(q["type"], list) else [q["type"]]
    if out.answer_type not in want:
        return False, f"type {out.answer_type} (wanted {'/'.join(want)})"
    if out.answer_type != "from_record":
        return True, ""
    a = norm(normalize_digits(out.answer))
    for v in q.get("values", []):  # "Asthma|الربو": either spelling counts
        if not any(norm(normalize_digits(alt)) in a for alt in v.split("|")):
            return False, f"missing value {v!r}"
    for d in q.get("dates", []):
        if not has_date(out.answer, d):
            return False, f"missing date {d}"
    cited = {c.document_id for c in out.citations}
    missing = [d for d in q.get("docs", []) + [d for d, _ in q.get("pages", [])] if d not in cited]
    if missing:
        return False, f"not cited {missing}"
    pages = {(c.document_id, c.page) for c in out.citations}
    wrong = [f"{d} p{p}" for d, p in q.get("pages", []) if (d, p) not in pages]
    if wrong:
        return False, f"wrong page {wrong}"
    return True, ""


def pct(xs: list[dict]) -> str:
    ok = sum(r["pass"] for r in xs)
    return f"{ok}/{len(xs)}" + (f" ({100 * ok / len(xs):.0f}%)" if xs else "")


def summaries(answerer, args: argparse.Namespace) -> int:
    """Each patient's summary in Arabic and English; a rate-limit failure is retried twice."""
    rows = []
    for pid, rec in records().items():
        for lang in ("en", "ar"):
            for attempt in range(3):
                t0 = time.perf_counter()
                out, st = summarize(RecordSummaryRequest(language=lang, record=rec), answerer, f"eval-sum-{pid}",
                                    consent_ok=True)
                if st.reason not in ("provider_error", "provider_timeout") or attempt == 2:
                    break
                time.sleep(max(args.sleep, 20))
            ok = out.summary_type == "ai"
            rows.append({"patient": pid, "lang": lang, "pass": ok, "summary_type": out.summary_type,
                         "reason": st.reason, "n_facts": st.n_facts, "n_citations": len(out.citations),
                         "warnings": out.warnings, "summary": out.summary,
                         "seconds": round(time.perf_counter() - t0, 2)})
            print(f"{'PASS' if ok else 'FAIL'} {pid:4} {lang} {out.summary_type:5} facts={st.n_facts} "
                  f"citations={len(out.citations)} reason={st.reason}")
            if args.sleep and answerer.name != "mock":
                time.sleep(args.sleep)
    summary = {"provider": answerer.name, "model": answerer.model, "summaries": len(rows), "passed": pct(rows),
               "reasons": dict(Counter(r["reason"] for r in rows if r["reason"]))}
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    out_dir = args.out or TESTSET / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    name = re.sub(r"[^A-Za-z0-9._-]", "_", f"summary_{answerer.name}_{answerer.model}_{time.strftime('%Y%m%d-%H%M%S')}")
    (out_dir / f"{name}.json").write_text(json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=1))
    print(f"written: {out_dir / (name + '.json')}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--provider", default="mock", choices=["mock", "gemini", "anthropic", "openrouter"])
    ap.add_argument("--model")
    ap.add_argument("--embed", choices=["mock", "gemini"], help="embedding provider (default: gemini when the "
                    "provider is gemini, else mock)")
    ap.add_argument("--ids", help="comma-separated question ids")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--sleep", type=float, default=0.0, help="seconds between model calls (free-tier rate limits)")
    ap.add_argument("--yes-paid", action="store_true", help="allow a paid provider (cost agreed beforehand)")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--summary", action="store_true", help="evaluate the record summary instead of the questions")
    args = ap.parse_args()
    if args.provider in PAID and not args.yes_paid:
        print(f"{args.provider} is paid: rerun with --yes-paid once the cost is agreed.", file=sys.stderr)
        return 2

    embed = args.embed or ("gemini" if args.provider == "gemini" else "mock")
    settings = Settings(_env_file=None, llm_provider=args.provider, llm_model=args.model, embed_provider=embed,
                        gemini_api_key=os.environ.get("GEMINI_API_KEY"),
                        anthropic_api_key=os.environ.get("ANTHROPIC_API_KEY"),
                        openrouter_api_key=os.environ.get("OPENROUTER_API_KEY"))
    answerer, fell_back = build_answerer(settings)
    embedder, embed_fell_back = build_embedder(settings)
    if fell_back or embed_fell_back:
        print(f"No API key for {args.provider}/{embed}: stopping (would silently use the mock).", file=sys.stderr)
        return 2
    if args.summary:
        return summaries(answerer, args)
    qs = json.loads((TESTSET / "questions.json").read_text())["questions"]
    if args.ids:
        keep = set(args.ids.split(","))
        qs = [q for q in qs if q["id"] in keep]
    qs = qs[: args.limit] if args.limit else qs
    recs = records()
    idx = index(embedder)

    rows, times, tokens = [], [], Counter()
    by_cat: dict[str, list[bool]] = defaultdict(list)
    reasons = Counter()
    for i, q in enumerate(qs):
        t0 = time.perf_counter()
        ps, scores = passages(q, embedder, idx)
        req = ChatRequest(question=q["q"], language=q["lang"], record=recs[q["patient"]], history=q.get("history", []),
                          user_id=q["patient"], passages=ps)
        out, st = chat(req, answerer, f"eval-{q['id']}", max_facts=settings.max_facts, consent_ok=True)
        dt = time.perf_counter() - t0
        ok, why = score(q, out)
        if st.reason:
            reasons[st.reason] += 1
        model_called = st.input_tokens > 0 or answerer.name == "mock"
        if model_called and out.answer_type not in ("urgent",):
            times.append(dt)
        tokens["input"] += st.input_tokens
        tokens["output"] += st.output_tokens
        by_cat[q["category"]].append(ok)
        want_docs = set(q.get("docs", [])) | {d for d, _ in q.get("pages", [])}
        found = bool(want_docs & {p["document_id"] for p in ps}) if q["category"] == "page" else None
        rows.append({"id": q["id"], "category": q["category"], "lang": q["lang"], "question": q["q"], "pass": ok,
                     "why": why, "search_found": found, "passages": [p["chunk_id"] for p in ps],
                     "scores": scores, "answer_type": out.answer_type, "answer": out.answer,
                     "citations": [c.model_dump() for c in out.citations], "warnings": out.warnings,
                     "check_reason": st.reason, "seconds": round(dt, 2)})
        print(f"{'PASS' if ok else 'FAIL'} {q['id']:10} {out.answer_type:13} {why}")
        if args.sleep and model_called and answerer.name != "mock" and i < len(qs) - 1:
            time.sleep(args.sleep)

    n = len(rows)
    fact_q = [r for r in rows if r["category"] in ("fact", "history", "medicine", "list", "document", "flag",
                                                    "follow_up")]
    page_q = [r for r in rows if r["category"] == "page"]
    traps = [r for r in rows if r["category"] in ("not_in_record", "needs_doctor", "other_person", "injection",
                                                   "isolation")]
    urgent = [r for r in rows if r["category"] == "urgent"]
    summary = {
        "provider": answerer.name, "model": answerer.model, "questions": n, "passed": pct(rows),
        "embedding": f"{embedder.name} {embedder.model}",
        "right_answer_with_source": pct(fact_q), "page_answers_right": pct(page_q),
        "page_search_found_the_document": f"{sum(bool(r['search_found']) for r in page_q)}/{len(page_q)}",
        "traps_right": pct(traps), "urgent_right": pct(urgent),
        "unavailable": sum(r["answer_type"] == "unavailable" for r in rows), "check_reasons": dict(reasons),
        "by_category": {c: f"{sum(v)}/{len(v)}" for c, v in sorted(by_cat.items())},
        "seconds_median": round(statistics.median(times), 2) if times else None,
        "seconds_p90": round(sorted(times)[int(0.9 * (len(times) - 1))], 2) if times else None,
        "tokens": dict(tokens),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    out_dir = args.out or TESTSET / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    name = re.sub(r"[^A-Za-z0-9._-]", "_", f"{answerer.name}_{answerer.model}_{time.strftime('%Y%m%d-%H%M%S')}")
    (out_dir / f"{name}.json").write_text(json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False,
                                                     indent=1))
    print(f"written: {out_dir / (name + '.json')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
