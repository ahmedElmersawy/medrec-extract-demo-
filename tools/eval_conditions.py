"""Measure condition (diagnosis) reading from pages (Layer 0, v1.1) on made-up documents with a known answer.

12 fictional documents (English, Arabic, mixed), each as a PDF with a text layer and as a photo-like image, so both
the text and the vision routes are measured. Traps: a suspected / "rule out" diagnosis, family history, symptoms
only, high lab values (not a diagnosis), a normal scan, a prescription with medicines only (never infer a condition
from a medicine). Fully synthetic: safe for the free Gemini key. Document helpers are shared with eval_allergies.

    uv run --extra service --extra service-gemini python tools/eval_conditions.py [--provider gemini] [--model M]

Writes downloaded_test_data/condition_eval/<model>.json (git-ignored) and prints the scores.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eval_allergies import ROOT, page_image, page_pdf, score  # also puts the service on sys.path
from fastapi.testclient import TestClient

OUT = ROOT / "downloaded_test_data" / "condition_eval"

# (id, language, body lines, expected conditions: each a list of accepted spellings)
CASES: list[tuple[str, str, list[str], list[list[str]]]] = [
    ("en_history", "en", ["Discharge summary", "Past medical history: hypertension, type 2 diabetes (since 2015)",
                          "Diagnosis: community-acquired pneumonia", "Discharge medicines: Amoxicillin 1 g"],
     [["hypertension"], ["type 2 diabetes", "diabetes"], ["pneumonia", "community-acquired pneumonia"]]),
    ("en_ruleout", "en", ["Emergency note", "Provisional diagnosis: ? appendicitis",
                          "Plan: ultrasound to rule out ovarian cyst"], []),
    ("en_family", "en", ["Clinic letter", "Family history: father had a heart attack; mother has diabetes.",
                         "Diagnosis: tension headache", "Plan: review in 3 months"], [["tension headache"]]),
    ("en_symptoms", "en", ["Clinic note", "Complaint: cough and fever for 3 days", "Examination: chest clear",
                           "Plan: paracetamol, review if worse"], []),
    ("en_lab_high", "en", ["Laboratory report", "HbA1c 8.1 % (H) 4.0 - 5.6",
                           "Fasting glucose 9.2 mmol/L (H) 3.9 - 5.5"], []),
    ("en_normal_scan", "en", ["Radiology report", "CT brain without contrast.",
                              "No evidence of stroke or bleeding. Impression: normal study."], []),
    ("en_rx_only", "en", ["Prescription", "Metformin 500 mg twice daily", "Atorvastatin 20 mg at night"], []),
    ("en_problem_list", "en", ["Clinic summary", "Problem list: 1. Asthma 2. Hypothyroidism (on levothyroxine)",
                               "3. Iron deficiency anaemia - resolved"],
     [["asthma"], ["hypothyroidism"], ["iron deficiency anaemia", "iron deficiency anemia"]]),
    ("ar_two", "ar", ["ملخص خروج", "التشخيص: التهاب رئوي", "التاريخ المرضي: ارتفاع ضغط الدم"],
     [["التهاب رئوي", "الالتهاب الرئوي", "pneumonia"], ["ارتفاع ضغط الدم", "ضغط الدم", "hypertension"]]),
    ("ar_suspected", "ar", ["تقرير طوارئ", "التشخيص المبدئي: اشتباه التهاب الزائدة الدودية", "الخطة: أشعة صوتية"], []),
    ("ar_family", "ar", ["تقرير طبي", "التاريخ العائلي: الأب مصاب بالسكري", "التشخيص: التهاب الحلق"],
     [["التهاب الحلق", "التهاب البلعوم", "pharyngitis", "sore throat"]]),
    ("mixed", "mixed", ["Discharge summary / ملخص خروج", "Diagnosis / التشخيص: renal colic",
                        "Past history / التاريخ المرضي: gout"], [["renal colic"], ["gout", "النقرس"]]),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", default="gemini")
    ap.add_argument("--model", default="gemini-3.5-flash-lite")
    a = ap.parse_args()
    from app.config import Settings
    from app.main import create_app

    env = dict(x.split("=", 1) for x in (ROOT / "services/ingestion/.env").read_text().splitlines()
               if "=" in x and not x.startswith("#"))
    key = os.environ.get("GEMINI_API_KEY") or env.get("GEMINI_API_KEY", "")
    if not key:
        raise SystemExit("GEMINI_API_KEY is not set")
    s = Settings(_env_file=None, internal_api_key="eval-key-123456", llm_provider=a.provider,
                 gemini_api_key=key, text_model=a.model, vision_model=a.model, response_profile="v1.1")
    client = TestClient(create_app(s))
    h = {"X-Internal-API-Key": "eval-key-123456", "X-Patient-Consent": "store,ai,abroad"}
    rows = []
    for cid, lang, lines, expected in CASES:
        pdf = page_pdf(lines, lang)
        for route, data, name in (("text", pdf, f"{cid}.pdf"), ("image", page_image(pdf), f"{cid}.png")):
            for attempt in range(4):
                r = client.post("/api/v1/ai/ingest-upload", files={"file": (name, data)}, headers=h)
                if r.status_code not in (429, 502, 503):
                    break
                time.sleep(10 * (attempt + 1))
            body = r.json()
            if r.status_code != 200:
                rows.append({"case": cid, "route": route, "error": body.get("error_code")})
                print(f"{cid:16} {route:5} ERROR {body.get('error_code')}", flush=True)
                continue
            found = [x["name"] for x in body["conditions"]]
            sc = score(found, expected)
            rows.append({"case": cid, "route": route, "language": lang, "served_route": body["routes"][0]["branch"],
                         "found": found, "onsets": [x["onset"] for x in body["conditions"]], **sc,
                         "warnings": body["warnings"], "review": body["review_reasons"]})
            print(f"{cid:16} {route:5} ({body['routes'][0]['branch']:8}) {sc['found']}/{sc['expected']} "
                  f"extra={sc['extra']} {found}", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{a.model}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
    ok = [x for x in rows if "error" not in x]
    for route in ("text", "image"):
        rs = [x for x in ok if x["route"] == route]
        exp = sum(x["expected"] for x in rs)
        print(f"{route}: conditions found {sum(x['found'] for x in rs)}/{exp}, wrong items "
              f"{sum(len(x['extra']) for x in rs)}, documents fully right "
              f"{sum(x['found'] == x['expected'] and not x['extra'] for x in rs)}/{len(rs)}")
    print(f"errors: {len(rows) - len(ok)}")


if __name__ == "__main__":
    main()
