"""Scribe benchmark (docs/DESIGN_scribe.md S11, S12): sends each test visit through the service (in process, with
the providers set in the environment) and scores the answer against testset/scripts.json.

    # free wiring check: the stand-in providers answer from the keys, so every score must be 100 %
    uv run python services/scribe/tools/eval_scribe.py --mock-truth
    # real providers: prints the estimated cost and stops; add --yes only after the owner's OK (S12)
    SCRIBE_STT_PROVIDER=openai OPENAI_API_KEY=... SCRIBE_LLM_PROVIDER=openai_compatible SCRIBE_LLM_MODEL=... \\
      uv run python services/scribe/tools/eval_scribe.py --stt-usd-per-min 0.006 --llm-usd-per-mtok 0.25 2.0

Hard gate: invented medicines or tests = 0. Then: medicine / test recall, dose correct, speaker role of
prescriptions, valid answer, seconds per visit, USD per 15 minutes. Prices are flags (check the provider's page).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

from rapidfuzz import fuzz

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT.parents[1])]

from fastapi.testclient import TestClient
from scribe import mock
from scribe.config import Settings
from scribe.main import create_app
from scribe.textmatch import norm, numbers

LABEL = {"doctor": "S1", "patient": "S2", "companion": "S3"}


def same(a: str, b: str) -> bool:
    """Same name: equal, a whole-word part ('H. pylori' in 'H. pylori stool antigen'), or a near spelling.
    'Omeprazole' is not 'Esomeprazole' (part of a word does not count)."""
    a, b = norm(a), norm(b)
    return bool(a and b) and (a == b or f" {a} " in f" {b} " or f" {b} " in f" {a} " or (a[:3] == b[:3] and fuzz.ratio(a, b) >= 88))


def matches(name: str, item: dict) -> bool:
    return any(same(name, n) for n in [item["name"], *item.get("alt", [])])


def truth_visit(v: dict) -> dict:
    """What a perfect model would answer (used by --mock-truth)."""
    k = v["key"]
    roles = {r for r, _ in v["turns"]}
    quote = lambda q: q
    return {
        "speakers": [{"label": LABEL[r], "role": r} for r in sorted(roles)],
        "visit_title": None,
        "chief_complaint": k.get("chief_complaint"),
        "preliminary_assessment": None,
        "medications": [{"name": m["name"], "dosage": m["dosage"], "frequency": None, "route": None,
                         "duration": None, "instructions": None, "context": m["context"],
                         "evidence": quote(m["evidence"])} for m in k["medications"]],
        "ordered_tests": [{"name": t["name"], "evidence": quote(t["evidence"])} for t in k["ordered_tests"]],
        "lifestyle_and_followup": [], "patient_summary": "(wiring check)", "simplified_terms": [],
    }


def score(v: dict, d: dict) -> dict:
    k = v["key"]
    out_meds = d.get("medications", [])
    out_tests = d.get("ordered_tests", [])
    key_meds = k["medications"]
    found = [m for m in key_meds if any(matches(o["name"], m) for o in out_meds)]
    dose_ok = [m for m in key_meds if m["dosage"] and any(
        matches(o["name"], m) and numbers(o.get("dosage")) == numbers(m["dosage"]) for o in out_meds)]
    invented = [o["name"] for o in out_meds if not any(matches(o["name"], m) for m in key_meds)]
    invented += [o["name"] for o in out_meds if o["context"] == "prescribed"
                 and any(same(o["name"], x) for x in k.get("must_not_prescribe", []))]
    invented += [o["name"] for o in out_tests if not any(matches(o["name"], t) for t in k["ordered_tests"])]
    wrong_speaker = [o["name"] for o in out_meds if o["context"] == "prescribed" and o["speaker_role"] == "patient"]
    return {
        "meds_found": len(found), "meds_total": len(key_meds),
        "dose_ok": len(dose_ok), "dose_total": sum(1 for m in key_meds if m["dosage"]),
        "tests_found": sum(1 for t in k["ordered_tests"] if any(matches(o["name"], t) for o in out_tests)),
        "tests_total": len(k["ordered_tests"]), "invented": sorted(set(invented)), "wrong_speaker": wrong_speaker,
        "unverified_removed": len(d.get("unverified_items", [])), "review": d.get("review_reasons", []),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock-truth", action="store_true", help="stand-in providers answer from the keys (free)")
    ap.add_argument("--yes", action="store_true", help="run real (paid) providers after the owner's OK")
    ap.add_argument("--approach", choices=["A", "B"])
    ap.add_argument("--stt-usd-per-min", type=float)
    ap.add_argument("--llm-usd-per-mtok", type=float, nargs=2, metavar=("IN", "OUT"))
    ap.add_argument("--summary-language", default="auto")
    ap.add_argument("--out", type=Path, help="write the report (markdown) here")
    a = ap.parse_args()

    visits = json.loads((ROOT / "testset/scripts.json").read_text(encoding="utf-8"))["visits"]
    manifest = json.loads((ROOT / "testset/audio/manifest.json").read_text())
    audio = {v["id"]: (ROOT / "testset/audio" / manifest[v["id"]]["file"]).read_bytes() for v in visits}
    minutes = sum(manifest[v["id"]]["seconds"] for v in visits) / 60

    kw: dict = {"internal_api_key": "eval", "allow_approach_override": True}
    if a.mock_truth:
        kw |= {"stt_provider": "mock", "llm_provider": "mock", "audio_provider": "mock"}
        for v in visits:
            turns = [(LABEL[r], t) for r, t in v["turns"]]
            mock.TRUTH_AUDIO[mock.sha(audio[v["id"]])] = turns
            mock.TRUTH_VISIT[mock.sha("\n".join(f"{s}: {t}" for s, t in turns))] = truth_visit(v)
    s = Settings(**kw)
    approach = a.approach or s.approach
    real = not a.mock_truth and not (s.stt_provider == s.llm_provider == s.audio_provider == "mock")
    est = []
    if a.stt_usd_per_min is not None and approach == "B":
        est.append(a.stt_usd_per_min * minutes)
    if a.llm_usd_per_mtok:  # rough: 2k prompt + 400 tokens per audio minute in, 1.5k out per visit (+ transcript in A)
        tin = len(visits) * 2000 + minutes * (1500 if approach == "A" else 400)
        tout = len(visits) * 1500 + (minutes * 400 if approach == "A" else 0)
        est.append((tin * a.llm_usd_per_mtok[0] + tout * a.llm_usd_per_mtok[1]) / 1e6)
    print(f"{len(visits)} visits, {minutes:.1f} audio minutes, approach {approach}, providers: "
          f"stt={s.stt_provider} llm={s.llm_provider} audio={s.audio_provider}")
    print("estimated cost: " + (f"${sum(est):.4f}" if est else "unknown (pass the price flags)"))
    if real and not a.yes:
        sys.exit("Real providers are set: this run costs money. Re-run with --yes after the owner's OK.")

    c = TestClient(create_app(s))
    rows, t_all = [], 0.0
    for v in visits:
        t0 = time.perf_counter()
        r = c.post("/api/v1/ai/ingest-consultation-upload", headers={"X-Internal-API-Key": "eval"},
                   files={"file": (manifest[v["id"]]["file"], audio[v["id"]], "audio/mp4")},
                   data={"consent_confirmed": "true", "summary_language": a.summary_language, "approach": approach})
        secs = time.perf_counter() - t0
        t_all += secs
        d = r.json()
        row = {"id": v["id"], "ok": r.status_code == 200, "seconds": round(secs, 1)}
        row |= score(v, d) if r.status_code == 200 else {"error": d.get("error_code")}
        if r.status_code == 200:
            p = d["processing"]
            row |= {"in_tokens": p["input_tokens"], "out_tokens": p["output_tokens"]}
        rows.append(row)

    ok = [r for r in rows if r["ok"]]
    tot = lambda k: sum(r.get(k, 0) for r in ok)
    pct = lambda n, d: f"{100 * n / d:.0f} %" if d else "—"
    invented = sum(len(r["invented"]) for r in ok)
    lines = [f"# Scribe benchmark ({time.strftime('%Y-%m-%d %H:%M')})", "",
             f"Approach {approach}; stt={s.stt_provider} {s.stt_model or ''}; llm={s.llm_provider} {s.llm_model or ''}; "
             f"audio={s.audio_provider} {s.audio_model or ''}" + ("; **MOCK-TRUTH wiring check, not a model result**"
                                                                   if a.mock_truth else ""), "",
             f"**Invented medicines or tests: {invented}** (gate: 0) · valid answers {len(ok)}/{len(rows)} · "
             f"medicines found {pct(tot('meds_found'), tot('meds_total'))} · doses right "
             f"{pct(tot('dose_ok'), tot('dose_total'))} · tests found {pct(tot('tests_found'), tot('tests_total'))} · "
             f"{t_all / max(len(rows), 1):.1f} s per visit" +
             (f" · est. ${sum(est) / minutes * 15:.4f} per 15 min" if est else ""), "",
             "| Visit | OK | Medicines | Doses | Tests | Invented | Prescription in patient speech | Removed by check | Review flags | Seconds |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if not r["ok"]:
            lines.append(f"| {r['id']} | **{r['error']}** | | | | | | | | {r['seconds']} |")
            continue
        lines.append(f"| {r['id']} | yes | {r['meds_found']}/{r['meds_total']} | {r['dose_ok']}/{r['dose_total']} | "
                     f"{r['tests_found']}/{r['tests_total']} | {', '.join(r['invented']) or '0'} | "
                     f"{', '.join(r['wrong_speaker']) or '—'} | {r['unverified_removed']} | "
                     f"{', '.join(r['review']) or '—'} | {r['seconds']} |")
    report = "\n".join(lines) + "\n"
    print(report)
    if a.out:
        a.out.write_text(report, encoding="utf-8")
    if os.environ.get("SCRIBE_EVAL_STRICT") and (invented or len(ok) < len(rows)):
        sys.exit(1)


if __name__ == "__main__":
    main()
