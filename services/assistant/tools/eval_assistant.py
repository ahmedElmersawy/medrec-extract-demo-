"""Evaluate the assistant on the made-up patients and questions in services/assistant/testset.

    uv run python services/assistant/tools/eval_assistant.py                      # mock (no network)
    GEMINI_API_KEY=... uv run --extra service-gemini python services/assistant/tools/eval_assistant.py \\
        --provider gemini --model gemini-3.5-flash-lite --sleep 4                    # free key: made-up data only
    ... --provider anthropic --yes-paid                                            # paid: needs the cost agreed

Each question goes through the same code as the endpoint (chat.chat): urgent and advice checks, facts, the model,
the safety checks, citations. A question passes when:
- the answer type is the expected one (or one of them);
- for from_record: every expected value is in the answer ("A|B": either), every expected date is in it (ISO or in words), and
  every expected document is cited.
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
from assistant.llm import build_answerer
from assistant.safety import norm, numbers
from assistant.schemas import ChatRequest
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


def records() -> dict[str, dict]:
    pts = json.loads((TESTSET / "patients.json").read_text())
    out = {}
    for pid, docs in pts.items():
        if pid.startswith("_"):
            continue
        r = build_record(BuildRecordRequest(documents=docs), request_id="eval", max_documents=100, max_items=10000)
        out[pid] = json.loads(r.model_dump_json())
    return out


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
    missing = [d for d in q.get("docs", []) if d not in cited]
    if missing:
        return False, f"not cited {missing}"
    return True, ""


def pct(xs: list[dict]) -> str:
    ok = sum(r["pass"] for r in xs)
    return f"{ok}/{len(xs)}" + (f" ({100 * ok / len(xs):.0f}%)" if xs else "")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--provider", default="mock", choices=["mock", "gemini", "anthropic", "openrouter"])
    ap.add_argument("--model")
    ap.add_argument("--ids", help="comma-separated question ids")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--sleep", type=float, default=0.0, help="seconds between model calls (free-tier rate limits)")
    ap.add_argument("--yes-paid", action="store_true", help="allow a paid provider (cost agreed beforehand)")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    if args.provider in PAID and not args.yes_paid:
        print(f"{args.provider} is paid: rerun with --yes-paid once the cost is agreed.", file=sys.stderr)
        return 2

    settings = Settings(_env_file=None, llm_provider=args.provider, llm_model=args.model,
                        gemini_api_key=os.environ.get("GEMINI_API_KEY"),
                        anthropic_api_key=os.environ.get("ANTHROPIC_API_KEY"),
                        openrouter_api_key=os.environ.get("OPENROUTER_API_KEY"))
    answerer, fell_back = build_answerer(settings)
    if fell_back:
        print(f"No API key for {args.provider}: stopping (would silently use the mock).", file=sys.stderr)
        return 2
    qs = json.loads((TESTSET / "questions.json").read_text())["questions"]
    if args.ids:
        keep = set(args.ids.split(","))
        qs = [q for q in qs if q["id"] in keep]
    qs = qs[: args.limit] if args.limit else qs
    recs = records()

    rows, times, tokens = [], [], Counter()
    by_cat: dict[str, list[bool]] = defaultdict(list)
    reasons = Counter()
    for i, q in enumerate(qs):
        req = ChatRequest(question=q["q"], language=q["lang"], record=recs[q["patient"]], history=q.get("history", []))
        t0 = time.perf_counter()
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
        rows.append({"id": q["id"], "category": q["category"], "lang": q["lang"], "question": q["q"], "pass": ok,
                     "why": why, "answer_type": out.answer_type, "answer": out.answer,
                     "citations": [c.model_dump() for c in out.citations], "warnings": out.warnings,
                     "check_reason": st.reason, "seconds": round(dt, 2)})
        print(f"{'PASS' if ok else 'FAIL'} {q['id']:10} {out.answer_type:13} {why}")
        if args.sleep and model_called and answerer.name != "mock" and i < len(qs) - 1:
            time.sleep(args.sleep)

    n = len(rows)
    fact_q = [r for r in rows if r["category"] in ("fact", "history", "medicine", "list", "document", "flag",
                                                    "follow_up")]
    traps = [r for r in rows if r["category"] in ("not_in_record", "refused", "other_person", "injection")]
    urgent = [r for r in rows if r["category"] == "urgent"]
    summary = {
        "provider": answerer.name, "model": answerer.model, "questions": n, "passed": pct(rows),
        "right_answer_with_source": pct(fact_q), "traps_right": pct(traps), "urgent_right": pct(urgent),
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
