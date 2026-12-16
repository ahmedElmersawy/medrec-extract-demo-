"""Measure the document reader (Layer 0, v1.1) on made-up US documents with a known answer (plan item U5).

8 fictional US documents: two lab reports (mg/dL, Labcorp-style units, MM/DD/YYYY dates), a portal printout, a
discharge summary, a pharmacy label, an insurer statement (a trap: prices are not results), an after-visit summary
with US vitals (lb, °F, feet and inches) and a radiology report. Each is read as a US Letter PDF with a text layer
and as a photo-like image, with DATE_MONTH_FIRST=true as in the US copy. Every name, number and address is made up:
safe for the free Gemini key.

It also checks, without any model, that the masking (medrec/deid.py) removes every made-up identifier on the page
and keeps every expected value.

    uv run --extra service --extra service-gemini python tools/eval_us_documents.py [--model M] [--mock]

Writes downloaded_test_data/us_eval/<model>.json (git-ignored) and prints the scores.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "services" / "ingestion"), str(ROOT)]

import pymupdf
from fastapi.testclient import TestClient

from medrec.catalog import normalize_name, normalize_unit
from medrec.deid import mask_text

OUT = ROOT / "downloaded_test_data" / "us_eval"


@dataclass
class Case:
    id: str
    kind: str  # expected document_type
    lines: list[str]
    dates: set[str]  # accepted ISO report dates
    labs: list[tuple[list[str], str, str]] = field(default_factory=list)  # (accepted names, value, unit)
    meds: list[list[str]] = field(default_factory=list)  # accepted names
    allergies: list[list[str]] = field(default_factory=list)
    conditions: list[list[str]] = field(default_factory=list)
    vitals: list[str] = field(default_factory=list)  # values as printed
    secrets: list[str] = field(default_factory=list)  # made-up identifiers the masking must remove


CASES = [
    Case("us_cmp_lipid", "laboratory_report", [
        "Fictional Reference Laboratories (synthetic test document)",
        "Patient: Test Person Delta      DOB: 07/22/1968      Sex: F",
        "Address: 1200 Lakeview Dr, Springfield, IL 62704      Phone: (555) 010-4477",
        "Member ID: XYZ123456789      Ordering Physician: Test Doctor One, MD",
        "Collected: 04/03/2026 07:45 AM      Reported: 04/03/2026 02:10 PM",
        "",
        "Test                        Result    Flag    Units            Reference Interval",
        "Glucose                     112       High    mg/dL            70-99",
        "BUN                         18                mg/dL            6-24",
        "Creatinine                  0.91              mg/dL            0.57-1.00",
        "eGFR                        74                mL/min/1.73      >59",
        "Sodium                      139               mmol/L           134-144",
        "Potassium                   4.6               mmol/L           3.5-5.2",
        "Cholesterol, Total          214       High    mg/dL            100-199",
        "Triglycerides               165       High    mg/dL            0-149",
        "HDL Cholesterol             48                mg/dL            >39",
        "LDL Chol Calc (NIH)         135       High    mg/dL            0-99",
        "Hemoglobin A1c              6.1       High    %                4.8-5.6",
    ], {"2026-04-03"}, labs=[
        (["glucose"], "112", "mg/dL"), (["bun", "urea nitrogen"], "18", "mg/dL"), (["creatinine"], "0.91", "mg/dL"),
        (["egfr"], "74", "mL/min/1.73"), (["sodium"], "139", "mmol/L"), (["potassium"], "4.6", "mmol/L"),
        (["cholesterol, total", "total cholesterol"], "214", "mg/dL"), (["triglycerides"], "165", "mg/dL"),
        (["hdl"], "48", "mg/dL"), (["ldl"], "135", "mg/dL"), (["a1c"], "6.1", "%")],
        secrets=["Test Person Delta", "07/22/1968", "1200 Lakeview Dr", "62704", "010-4477", "XYZ123456789",
                 "Test Doctor One"]),
    Case("us_cbc", "laboratory_report", [
        "Fictional Clinical Labs (synthetic test document)",
        "Patient: Test Person Theta      DOB: 02/14/1990      Acct #: 55120934",
        "Collected: 11/05/2026      Received: 11/05/2026      Reported: 11/05/2026",
        "",
        "CBC With Differential/Platelet",
        "WBC                 6.2           x10E3/uL     3.4-10.8",
        "RBC                 4.12          x10E6/uL     3.77-5.28",
        "Hemoglobin          12.1          g/dL         11.1-15.9",
        "Hematocrit          36.8          %            34.0-46.6",
        "MCV                 89            fL           79-97",
        "Platelets           462     H     x10E3/uL     150-450",
    ], {"2026-11-05"}, labs=[
        (["wbc"], "6.2", "x10E3/uL"), (["rbc"], "4.12", "x10E6/uL"), (["hemoglobin"], "12.1", "g/dL"),
        (["hematocrit"], "36.8", "%"), (["mcv"], "89", "fL"), (["platelets"], "462", "x10E3/uL")],
        secrets=["Test Person Theta", "02/14/1990", "55120934"]),
    Case("us_portal", "laboratory_report", [
        "Fictional Health System - patient portal printout (synthetic test document)",
        "Test Person Iota",
        "",
        "Hemoglobin A1C - Final result (12/01/2026)",
        "   Value: 6.4 %      Normal range: 4.0 - 5.6 %      High",
        "TSH - Final result (12/01/2026)",
        "   Value: 2.150 uIU/mL      Normal range: 0.450 - 4.500 uIU/mL",
        "Vitamin D, 25-Hydroxy - Final result (12/01/2026)",
        "   Value: 21.4 ng/mL      Normal range: 30.0 - 100.0 ng/mL      Low",
    ], {"2026-12-01"}, labs=[(["a1c"], "6.4", "%"), (["tsh"], "2.150", "uIU/mL"), (["vitamin d"], "21.4", "ng/mL")]),
    Case("us_discharge", "discharge_summary", [
        "Fictional General Hospital (synthetic test document)",
        "DISCHARGE SUMMARY",
        "Patient: Test Person Epsilon      MRN: 00482913      DOB: 01/09/1955",
        "Admission Date: 03/02/2026      Discharge Date: 03/06/2026",
        "Attending Physician: Test Doctor Three, MD",
        "",
        "Discharge Diagnoses:",
        "1. Community-acquired pneumonia",
        "2. Type 2 diabetes mellitus",
        "3. Hypertension",
        "Rule out pulmonary embolism: CT angiogram negative.",
        "Allergies: Sulfa (hives); Shellfish",
        "",
        "Discharge Medications:",
        "Amoxicillin-clavulanate 875-125 mg tablet, 1 tablet by mouth twice daily for 5 days",
        "Metformin 500 mg tablet, 1 tablet by mouth twice daily with meals",
        "Lisinopril 10 mg tablet, 1 tablet by mouth once daily",
        "Follow up with your PCP in 1 week.",
    ], {"2026-03-06", "2026-03-02"}, meds=[["amoxicillin"], ["metformin"], ["lisinopril"]],
        allergies=[["sulfa"], ["shellfish"]],
        conditions=[["pneumonia"], ["diabetes"], ["hypertension"]],
        secrets=["Test Person Epsilon", "00482913", "01/09/1955", "Test Doctor Three"]),
    Case("us_rx_label", "prescription", [
        "Fictional Pharmacy #1234 (synthetic test document)",
        "Rx# 7654321      Date Filled: 10/02/2026",
        "Patient: Test Person Zeta      Phone: (555) 010-9876",
        "",
        "ATORVASTATIN 40 MG TABLET",
        "Take 1 tablet by mouth at bedtime",
        "Qty: 30      Refills: 3",
        "Prescriber: Test Doctor Two, MD",
    ], {"2026-10-02"}, meds=[["atorvastatin"]], secrets=["Test Person Zeta", "010-9876"]),
    Case("us_eob", "other", [
        "Fictional Health Plan (synthetic test document)",
        "EXPLANATION OF BENEFITS - THIS IS NOT A BILL",
        "Member: Test Person Eta      Member ID: W123456789      Group #: 004512",
        "Claim processed: 08/14/2026",
        "",
        "Service date   Service                     Billed     Plan allowed   You owe",
        "07/30/2026     Lipid panel (80061)         $85.00     $42.10         $8.42",
        "07/30/2026     Office visit (99213)        $180.00    $96.50         $25.00",
    ], {"2026-08-14", "2026-07-30"}, secrets=["Test Person Eta", "W123456789", "004512"]),
    Case("us_avs", "other", [
        "Fictional Family Medicine (synthetic test document)",
        "After Visit Summary      Visit date: 09/10/2026",
        "Test Person Kappa      DOB: 05/30/1979",
        "",
        "Vitals: BP 132/84   Pulse 76   Temp 98.6 °F   Weight 182 lb   Height 5' 10\"   SpO2 97%",
        "Allergies: No Known Drug Allergies",
        "Problems addressed today: Hypothyroidism",
        "Your doctor asked whether you might have sleep apnea; a sleep study was ordered.",
        "Your medication list:",
        "Levothyroxine 75 mcg tablet, take 1 tablet every morning before breakfast",
    ], {"2026-09-10"}, meds=[["levothyroxine"]], conditions=[["hypothyroidism"]],
        vitals=["132/84", "76", "98.6", "182", "97"], secrets=["Test Person Kappa", "05/30/1979"]),
    Case("us_radiology", "radiology_report", [
        "Fictional Imaging Center (synthetic test document)",
        "CHEST X-RAY, 2 VIEWS      Exam date: 02/11/2026",
        "Patient: Test Person Lambda      MRN: 00991234",
        "",
        "Findings: The lungs are clear. No pleural effusion. Heart size is normal.",
        "Impression: No acute cardiopulmonary process.",
        "Electronically signed by: Test Doctor Four, MD",
    ], {"2026-02-11"}, secrets=["Test Person Lambda", "00991234"]),
]


def page_pdf(lines: list[str]) -> bytes:
    """One US Letter page, fixed-width font so the table columns stay as printed."""
    doc = pymupdf.open()
    page = doc.new_page(width=612, height=792)
    y = 60
    for line in lines:
        page.insert_text((40, y), line, fontname="cour", fontsize=9)
        y += 14
    return doc.tobytes()


def page_image(pdf: bytes) -> bytes:
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        return doc[0].get_pixmap(dpi=150).tobytes("png")


def _has(found: str | None, accepted: list[str]) -> bool:
    f = normalize_name(found or "")
    return bool(f) and any(normalize_name(a) in f for a in accepted)


def score(case: Case, body: dict) -> dict:
    labs = body.get("labs", [])
    lab_hit, lab_wrong = 0, []
    for names, value, unit in case.labs:
        cands = [x for x in labs if _has(x.get("test_name"), names)]
        if any(x.get("value") == value and normalize_unit(x.get("unit") or "") == normalize_unit(unit) for x in cands):
            lab_hit += 1
        elif cands:
            lab_wrong.append(f"{names[0]}={cands[0].get('value')} {cands[0].get('unit')}")
    lab_extra = [x.get("test_name") for x in labs if not any(_has(x.get("test_name"), n) for n, _, _ in case.labs)]

    def items(key: str, name_key: str, expected: list[list[str]]) -> tuple[int, list]:
        got = [x.get(name_key) for x in body.get(key, [])]
        hit = sum(any(_has(g, acc) for g in got) for acc in expected)
        return hit, [g for g in got if not any(_has(g, acc) for acc in expected)]

    med_hit, med_extra = items("medications", "name", case.meds)
    all_hit, all_extra = items("allergies", "substance", case.allergies)
    con_hit, con_extra = items("conditions", "name", case.conditions)
    vit_values = [str(v.get("value") or "") for v in body.get("vitals", [])]
    vit_hit = sum(any(want in v for v in vit_values) for want in case.vitals)
    return {"type_ok": body.get("document_type") == case.kind, "document_type": body.get("document_type"),
            "date_ok": body.get("report_date") in case.dates, "report_date": body.get("report_date"),
            "report_date_original": body.get("report_date_original"),
            "labs": [lab_hit, len(case.labs)], "lab_wrong": lab_wrong, "lab_extra": lab_extra,
            "meds": [med_hit, len(case.meds)], "med_extra": med_extra,
            "allergies": [all_hit, len(case.allergies)], "allergy_extra": all_extra,
            "conditions": [con_hit, len(case.conditions)], "condition_extra": con_extra,
            "vitals": [vit_hit, len(case.vitals)]}


def masking_check() -> list[str]:
    """No model: every made-up identifier is masked, and every expected value is still there."""
    problems = []
    for c in CASES:
        out, _ = mask_text("\n".join(c.lines))
        problems += [f"{c.id}: not masked {s!r}" for s in c.secrets if s in out]
        problems += [f"{c.id}: value lost {v!r}" for _, v, _ in c.labs if v not in out]
    return problems


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="gemini-3.5-flash-lite")
    ap.add_argument("--mock", action="store_true", help="no model: checks the tool and the masking only")
    a = ap.parse_args()
    problems = masking_check()
    print("masking:", "all identifiers masked, all values kept" if not problems else problems, flush=True)
    from app.config import Settings
    from app.main import create_app

    kw: dict = {"llm_provider": "mock"}
    if not a.mock:
        env = dict(x.split("=", 1) for x in (ROOT / "services/ingestion/.env").read_text().splitlines()
                   if "=" in x and not x.startswith("#"))
        key = os.environ.get("GEMINI_API_KEY") or env.get("GEMINI_API_KEY", "")
        if not key:
            raise SystemExit("GEMINI_API_KEY is not set")
        kw = {"llm_provider": "gemini", "gemini_api_key": key, "text_model": a.model, "vision_model": a.model}
    s = Settings(_env_file=None, internal_api_key="eval-key-123456", response_profile="v1.1", date_month_first=True,
                 **kw)
    client = TestClient(create_app(s))
    h = {"X-Internal-API-Key": "eval-key-123456", "X-Patient-Consent": "store,ai,abroad"}
    rows = []
    for c in CASES:
        pdf = page_pdf(c.lines)
        for route, data, name in (("text", pdf, f"{c.id}.pdf"), ("image", page_image(pdf), f"{c.id}.png")):
            for attempt in range(5):
                r = client.post("/api/v1/ai/ingest-upload", files={"file": (name, data)}, headers=h)
                if r.status_code not in (429, 502, 503):
                    break
                time.sleep(15 * (attempt + 1))
            body = r.json()
            if r.status_code != 200:
                rows.append({"case": c.id, "route": route, "error": body.get("error_code")})
                print(f"{c.id:14} {route:5} ERROR {body.get('error_code')}", flush=True)
                continue
            sc = score(c, body)
            rows.append({"case": c.id, "route": route, "served_route": body["routes"][0]["branch"], **sc,
                         "review": body["review_reasons"]})
            print(f"{c.id:14} {route:5} type={'ok' if sc['type_ok'] else sc['document_type']} "
                  f"date={'ok' if sc['date_ok'] else sc['report_date']} labs={sc['labs']} meds={sc['meds']} "
                  f"allergies={sc['allergies']} conditions={sc['conditions']} vitals={sc['vitals']} "
                  f"wrong={sc['lab_wrong']} extra={sc['lab_extra'] + sc['med_extra'] + sc['allergy_extra'] + sc['condition_extra']}",
                  flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{'mock' if a.mock else a.model}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
    ok = [x for x in rows if "error" not in x]
    for route in ("text", "image"):
        rs = [x for x in ok if x["route"] == route]

        def tot(k: str, rs=rs) -> str:
            return f"{sum(x[k][0] for x in rs)}/{sum(x[k][1] for x in rs)}"

        extras = sum(len(x["lab_extra"]) + len(x["med_extra"]) + len(x["allergy_extra"]) + len(x["condition_extra"])
                     for x in rs)
        print(f"{route}: type {sum(x['type_ok'] for x in rs)}/{len(rs)}, date {sum(x['date_ok'] for x in rs)}/{len(rs)}, "
              f"labs {tot('labs')}, wrong values {sum(len(x['lab_wrong']) for x in rs)}, meds {tot('meds')}, "
              f"allergies {tot('allergies')}, conditions {tot('conditions')}, vitals {tot('vitals')}, "
              f"extra items {extras}")
    print(f"errors: {len(rows) - len(ok)}")


if __name__ == "__main__":
    main()
