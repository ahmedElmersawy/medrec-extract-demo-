"""Measure allergy reading from pages (Layer 0, v1.1) on made-up documents with a known answer.

12 fictional documents (English, Arabic, mixed), each as a PDF with a text layer and as a photo-like image, so both
the text and the vision routes are measured. Traps: "no known allergies", a relative's allergy, a side effect not
called an allergy, a question about an allergy, a lab report with no allergy section. Fully synthetic: safe for
the free Gemini key.

    uv run --extra service --extra service-gemini python tools/eval_allergies.py [--provider gemini] [--model M]

Writes downloaded_test_data/allergy_eval/<model>.json (git-ignored) and prints the scores.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "services" / "ingestion"), str(ROOT)]

import pymupdf
from fastapi.testclient import TestClient

from medrec.catalog import normalize_name

OUT = ROOT / "downloaded_test_data" / "allergy_eval"
FONTS = ROOT / "dataset" / "fonts"

# (id, language, body lines, expected allergies: each a list of accepted spellings)
CASES: list[tuple[str, str, list[str], list[list[str]]]] = [
    ("en_two", "en", ["Discharge summary", "Allergies: Penicillin (rash), Sulfa drugs",
                      "Diagnosis: community-acquired pneumonia", "Discharge medicines: Azithromycin 500 mg once daily"],
     [["penicillin"], ["sulfa", "sulfa drugs", "sulfonamides"]]),
    ("en_nkda", "en", ["Discharge summary", "Allergies: NKDA", "Diagnosis: appendicitis, appendectomy done"], []),
    ("en_family", "en", ["Clinic letter", "Allergies: none known",
                         "Family history: her mother is allergic to peanuts.", "Plan: review in 3 months"], []),
    ("en_side_effect", "en", ["Discharge summary", "Amoxicillin was stopped because of diarrhoea.",
                              "Allergies: Latex", "Discharge medicines: Doxycycline 100 mg twice daily"],
     [["latex"]]),
    ("en_rx", "en", ["Prescription", "Allergy: Aspirin - wheezing", "Paracetamol 500 mg 1+1+1 for 5 days"],
     [["aspirin"]]),
    ("en_question", "en", ["Radiology request", "Patient asked whether she is allergic to iodine contrast;",
                           "this has not been tested. Allergies: not recorded.", "Request: CT abdomen"], []),
    ("en_lab", "en", ["Laboratory report", "Hemoglobin 13.5 g/dL 13.0 - 17.0", "WBC 7.2 x10^9/L 4.0 - 11.0"], []),
    ("en_intolerance", "en", ["Dietitian note", "Intolerances: lactose (bloating)", "Advice: lactose-free diet"],
     [["lactose"]]),
    ("ar_one", "ar", ["ملخص خروج", "الحساسية: البنسلين (طفح جلدي)", "التشخيص: التهاب رئوي"],
     [["بنسلين", "البنسلين", "penicillin"]]),
    ("ar_none", "ar", ["ملخص خروج", "الحساسية: لا يوجد", "التشخيص: التهاب الزائدة الدودية"], []),
    ("ar_two", "ar", ["تقرير طبي", "المريض لديه حساسية من الفول السوداني والمأكولات البحرية", "الخطة: متابعة بعد شهر"],
     [["فول سوداني", "الفول السوداني", "peanut", "peanuts"], ["مأكولات بحرية", "المأكولات البحرية", "seafood"]]),
    ("mixed", "mixed", ["Discharge summary / ملخص خروج", "Allergies / الحساسية: Codeine (nausea)",
                        "Diagnosis / التشخيص: renal colic"], [["codeine"]]),
]

HEADER = ["Fictional Hospital (synthetic test document)", "Report date: 2026-03-04"]


def page_pdf(lines: list[str], lang: str) -> bytes:
    """One A4 page. Arabic goes through PyMuPDF's HTML box (shaped, right-to-left)."""
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    css = (f"@font-face {{font-family: ar; src: url({(FONTS / 'NotoSansArabic.ttf').name});}}"
           "* {font-family: ar, sans-serif; font-size: 12pt;} p {margin: 0 0 8pt 0;}")
    html = "".join(f'<p dir="{"rtl" if lang == "ar" else "auto"}">{x}</p>' for x in HEADER + lines)
    arch = pymupdf.Archive(str(FONTS))
    page.insert_htmlbox(pymupdf.Rect(50, 50, 545, 800), html, css=css, archive=arch)
    return doc.tobytes()


def page_image(pdf: bytes) -> bytes:
    """The same page as a PNG, as if photographed flat: the vision route."""
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        return doc[0].get_pixmap(dpi=150).tobytes("png")


def matches(found: str, accepted: list[str]) -> bool:
    f = normalize_name(found)
    return any(normalize_name(a) in f or f in normalize_name(a) for a in accepted if f)


def score(found: list[str], expected: list[list[str]]) -> dict:
    hit = [any(matches(f, acc) for f in found) for acc in expected]
    extra = [f for f in found if not any(matches(f, acc) for acc in expected)]
    return {"expected": len(expected), "found": sum(hit), "extra": extra}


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
                print(f"{cid:15} {route:5} ERROR {body.get('error_code')}", flush=True)
                continue
            found = [x["substance"] for x in body["allergies"]]
            sc = score(found, expected)
            rows.append({"case": cid, "route": route, "language": lang, "served_route": body["routes"][0]["branch"],
                         "found": found, **sc, "warnings": body["warnings"], "review": body["review_reasons"]})
            print(f"{cid:15} {route:5} ({body['routes'][0]['branch']:8}) {sc['found']}/{sc['expected']} "
                  f"extra={sc['extra']} {found}", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{a.model}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
    ok = [x for x in rows if "error" not in x]
    for route in ("text", "image"):
        rs = [x for x in ok if x["route"] == route]
        exp = sum(x["expected"] for x in rs)
        print(f"{route}: allergies found {sum(x['found'] for x in rs)}/{exp}, wrong items "
              f"{sum(len(x['extra']) for x in rs)}, documents fully right "
              f"{sum(x['found'] == x['expected'] and not x['extra'] for x in rs)}/{len(rs)}")
    print(f"errors: {len(rows) - len(ok)}")


if __name__ == "__main__":
    main()
