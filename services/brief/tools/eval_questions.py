"""How well a model writes suggested questions (D139), on MADE-UP patients only.

For each test patient (the six US / Saudi patients of the test page, and the brief's own test patients) and each
language, the brief is built with the patient's last 12 months, the model writes questions, and code checks them.
Prints, per run, how many model questions passed, the rejection reasons, and the questions. Nothing is stored.

    uv run --extra brief python services/brief/tools/eval_questions.py --provider mock
    uv run --extra brief python services/brief/tools/eval_questions.py --provider gemini --model gemini-3.5-flash-lite

The gemini run reads GEMINI_API_KEY from the environment or services/ingestion/.env. The patients are made up, so
the free key may be used here; never with real patient data (decision D119).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for p in (ROOT / "services" / "brief", ROOT / "services" / "record", ROOT / "services" / "brief" / "tests", ROOT):
    sys.path.insert(0, str(p))

from brief.build import build_brief
from brief.config import Settings
from brief.schemas import VisitBriefRequest
from brief.suggest import SENSITIVE, facts_from, gemini_writer, mock_writer, suggest
from record.build import build_record
from record.schemas import BuildRecordRequest

PATIENT_DIR = ROOT / "services" / "ingestion" / "app" / "static" / "patients"


def _key() -> str:
    if os.environ.get("GEMINI_API_KEY"):
        return os.environ["GEMINI_API_KEY"]
    env = ROOT / "services" / "ingestion" / ".env"
    for line in env.read_text().splitlines() if env.is_file() else []:
        if line.startswith("GEMINI_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"')
    return ""


def patients() -> list[tuple[str, list[dict], dict]]:
    out = []
    for f in sorted(PATIENT_DIR.glob("*.json")):
        if f.name == "index.json":
            continue
        d = json.loads(f.read_text())
        docs = [{k: x[k] for k in ("document_id", "needs_review", "extraction") if k in x} for x in d["documents"]]
        out.append((f.stem, docs, {"reason": "Follow-up visit"}))
    from patients import PATIENTS
    out += [(p.pid, p.documents, p.patient) for p in PATIENTS if p.documents]
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", choices=["mock", "gemini"], default="mock")
    ap.add_argument("--model", default="gemini-3.5-flash-lite")
    ap.add_argument("--langs", default="en,ar,both")
    ap.add_argument("--only", default="", help="comma-separated patient ids")
    ap.add_argument("--pause", type=float, default=4.0, help="seconds between model calls (free key limits)")
    a = ap.parse_args()
    s = Settings(_env_file=None, questions_model=a.model, gemini_api_key=_key() or None)
    totals: Counter = Counter()
    reasons: Counter = Counter()
    for pid, docs, patient in patients():
        if a.only and pid not in a.only.split(","):
            continue
        rec = build_record(BuildRecordRequest(documents=docs), request_id="eval", max_documents=500, max_items=50000)
        newest = max((d.date for d in rec.documents if d.date), default="2026-12-12")[:10]
        for lang in a.langs.split(","):
            req = VisitBriefRequest.model_validate({"record": rec.model_dump(mode="json"), "patient": patient,
                                                    "options": {"language": lang, "as_of": newest}})
            try:
                c = build_brief(req, as_of=date.fromisoformat(newest))
            except Exception as e:  # noqa: BLE001
                print(f"{pid:18} {lang:4} skipped: {type(e).__name__}")
                continue
            sensitive = any(SENSITIVE.search(f.text) for f in facts_from(c))
            writer = mock_writer if a.provider == "mock" else gemini_writer(s, f"{c.period_from} to {c.as_of}")
            rejected: list[str] = []
            t0 = time.perf_counter()
            qs = suggest(c, writer, rejected)
            secs = time.perf_counter() - t0
            ai = sum(q.source == "ai" for q in qs)
            totals["runs"] += 1
            totals["sensitive"] += sensitive
            totals["ai_questions"] += ai
            totals["runs_3_ai"] += ai >= 3
            reasons.update(rejected)
            tag = "sensitive: code only" if sensitive else f"ai {ai}/{len(qs)}"
            print(f"{pid:18} {lang:4} {tag:22} {secs:5.1f}s rejected={dict(Counter(rejected))}")
            for q in qs:
                print(f"    [{q.source}] {q.en or ''} {('| ' + q.ar) if q.ar else ''}")
            if a.provider == "gemini" and not sensitive:
                time.sleep(a.pause)
    print("\nTOTAL", dict(totals), "rejected:", dict(reasons))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
