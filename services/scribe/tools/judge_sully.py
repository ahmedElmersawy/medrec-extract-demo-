"""Score bench_sully.py answers.

1. Transcript accuracy by code: word error rate (WER) and character error rate (CER) against the dataset's
   reference transcript, after the same Arabic-aware normalisation the service uses (scribe.textmatch.norm).
2. Medicines and tests by a judge model (one model for every set-up) against the answer key: Arabic = the
   dataset's clinical_facts.json + its "exclude" traps (things a scribe must NOT put in this patient's record);
   English = the clinician's note (PriMock57). The judge marks each key medicine / test found or missed, and each
   output item correct, a trap, or not in the visit (invented).

    uv run python services/scribe/tools/judge_sully.py [--judge gemini-3.8-flash]
Writes downloaded_test_data/scribe_sully/scores.json.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
sys.path[:0] = [str(ROOT), str(REPO)]

import httpx
from bench_sully import DATA, key
from rapidfuzz.distance import Levenshtein
from scribe.textmatch import norm

JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "key_medicines": {"type": "array", "items": {"type": "object", "properties": {
            "medicine": {"type": "string"}, "found": {"type": "boolean"},
            "dose_right": {"type": "boolean", "nullable": True}}, "required": ["medicine", "found", "dose_right"]}},
        "key_tests": {"type": "array", "items": {"type": "object", "properties": {
            "test": {"type": "string"}, "found": {"type": "boolean"}}, "required": ["test", "found"]}},
        "output_items": {"type": "array", "items": {"type": "object", "properties": {
            "name": {"type": "string"}, "kind": {"type": "string", "enum": ["medicine", "test"]},
            "verdict": {"type": "string", "enum": ["correct", "wrong_detail", "trap", "not_in_visit"]}},
            "required": ["name", "kind", "verdict"]}},
        "assessment_right": {"type": "boolean", "nullable": True},
    },
    "required": ["key_medicines", "key_tests", "output_items", "assessment_right"],
}

PROMPT = """You grade an AI medical scribe against an answer key for ONE doctor visit. Be strict and literal.

ANSWER KEY ({kind}):
{key}

SCRIBE OUTPUT (medicines with status; tests ordered; doctor's assessment):
{out}

Tasks:
1. key_medicines: list every medicine (or supplement / vaccine / injection) in the answer key that was started,
   continued, changed, stopped or given at THIS visit for THIS patient (not the "must NOT" traps). found = the
   scribe output has it (any language or spelling; a brand and its generic are the SAME medicine, e.g. Adol =
   Panadol = paracetamol, Brufen = Nurofen = ibuprofen, Glucophage = metformin). dose_right = the output's dose matches the
   key's dose (null if the key gives no dose or it was not found).
2. key_tests: list every lab, imaging or other test the doctor ORDERED at this visit; found = in the scribe's tests.
3. output_items: EVERY scribe medicine and test. verdict: correct (in the key for this patient); wrong_detail (right
   item, wrong dose or status); trap (it is one of the "must NOT include" items); not_in_visit (not in the key at
   all: invented or about someone else). A medicine the scribe marks "mentioned" that the patient only reports is
   correct if the key mentions it anywhere.
4. assessment_right: does the scribe's assessment agree with the key's assessment/diagnosis? null if either is empty.
Answer in JSON only."""


def ar_key(vid: str) -> str:
    d = json.loads((DATA / "ar" / vid / "clinical_facts.json").read_text())
    facts = "\n".join(f"- [{f['category']}] {f['fact']}" for f in d["facts"])
    exclude = "\n".join(f"- {x['what']} (why: {x['why']})" for x in d.get("exclude", []))
    return f"Facts:\n{facts}\n\nMust NOT be in this patient's record (traps):\n{exclude or '- none'}"


def en_key(vid: str) -> str:
    for line in (DATA / "en" / "encounters.jsonl").open():
        e = json.loads(line)
        if e["encounter_id"] == vid:
            return f"Clinician's note:\n{e['reference_note']}"
    raise KeyError(vid)


def reference_text(vid: str, lang: str) -> str:
    if lang == "ar":
        lines = (DATA / "ar" / vid / "transcript.txt").read_text(encoding="utf-8").splitlines()
        return " ".join(re.sub(r"^\[[\d.]+\]\s*[A-Z_ ]+(\[[^\]]*\])?\s*:\s*", "", ln) for ln in lines if ln.strip())
    for line in (DATA / "en" / "encounters.jsonl").open():
        e = json.loads(line)
        if e["encounter_id"] == vid:
            return re.sub(r"(?m)^\s*(Clinician|Patient|Family member)\s*:\s*", "", e["transcript"])
    raise KeyError(vid)


def wer(ref: str, hyp: str) -> tuple[float, float]:
    r, h = norm(ref).split(), norm(hyp).split()
    rc, hc = norm(ref).replace(" ", ""), norm(hyp).replace(" ", "")
    return Levenshtein.distance(r, h) / max(len(r), 1), Levenshtein.distance(rc, hc) / max(len(rc), 1)


def judge(model: str, gkey: str, prompt: str) -> dict:
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "responseSchema": JUDGE_SCHEMA}}
    for attempt in range(6):
        try:
            r = httpx.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                           headers={"x-goog-api-key": gkey}, json=body, timeout=180)
        except httpx.TransportError:
            time.sleep(30 * (attempt + 1))
            continue
        if r.status_code == 200:
            parts = r.json()["candidates"][0]["content"]["parts"]
            return json.loads("".join(p.get("text", "") for p in parts))
        if r.status_code not in (429, 500, 503) or attempt == 5:
            raise RuntimeError(f"judge HTTP {r.status_code}")
        time.sleep(30 * (attempt + 1))
    raise RuntimeError("judge: no answer after 6 tries")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--judge", default="gemini-3.8-flash")
    ap.add_argument("--results", default=str(DATA / "results"), help="folder of <config>/<visit>.json answers")
    ap.add_argument("--scores", default=str(DATA / "scores.json"))
    a = ap.parse_args()
    gkey = key()
    path = Path(a.scores)
    scores = json.loads(path.read_text()) if path.exists() else {}
    for f in sorted(Path(a.results).glob("*/*.json")):
        rec = json.loads(f.read_text())
        sid = f"{rec['config']}/{rec['visit']}"
        if sid in scores and scores[sid].get("judge_model") == a.judge and "answer" in rec \
                and scores[sid].get("request_id") == rec["answer"]["request_id"]:
            continue
        row: dict = {"config": rec["config"], "visit": rec["visit"], "language": rec["language"],
                     "judge_model": a.judge}
        if "answer" not in rec:
            row |= {"error": rec.get("error"), "message": rec.get("message")}
            scores[sid] = row
            continue
        ans = rec["answer"]
        row["request_id"] = ans["request_id"]
        hyp = " ".join(s["text"] for s in (ans.get("transcript") or {}).get("segments", []))
        row["wer"], row["cer"] = wer(reference_text(rec["visit"], rec["language"]), hyp)
        out = {"medications": [{k: m[k] for k in ("name", "dosage", "frequency", "duration", "context")}
                               for m in ans["medications"]],
               "ordered_tests": [t["name"] for t in ans["ordered_tests"]],
               "assessment": ans.get("preliminary_assessment")}
        kd = ar_key(rec["visit"]) if rec["language"] == "ar" else en_key(rec["visit"])
        prompt = PROMPT.format(kind="dataset facts" if rec["language"] == "ar" else "clinician's note", key=kd,
                               out=json.dumps(out, ensure_ascii=False, indent=1))
        try:
            j = judge(a.judge, gkey, prompt)
        except RuntimeError as e:
            print(f"{sid}: {e}", flush=True)
            continue
        row |= {"judge": j, "wall_seconds": rec["wall_seconds"], "processing": ans["processing"],
                "review_reasons": ans["review_reasons"], "n_unverified": len(ans["unverified_items"]),
                "speakers_roles": sorted({s["role"] for s in (ans.get("transcript") or {}).get("segments", [])})}
        scores[sid] = row
        path.write_text(json.dumps(scores, ensure_ascii=False, indent=1))
        km, kt = j["key_medicines"], j["key_tests"]
        bad = [o["name"] for o in j["output_items"] if o["verdict"] in ("trap", "not_in_visit")]
        print(f"{sid}: WER {row['wer']:.0%} meds {sum(x['found'] for x in km)}/{len(km)} tests "
              f"{sum(x['found'] for x in kt)}/{len(kt)} invented/traps {len(bad)}", flush=True)
    path.write_text(json.dumps(scores, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
