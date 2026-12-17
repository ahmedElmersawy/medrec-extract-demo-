"""Six made-up patients with whole records (3 in the US, 3 in Saudi Arabia), for testing the assistant and the test
page. Every person, place, number and document here is invented. Nothing comes from a real patient.

Each record runs over 2 to 4 years: lab panels with trends, prescriptions with dose changes, a patient summary with
allergies and conditions, phone vitals, and written reports (X-ray, CT, MRI, ultrasound, echo, DEXA, mammogram,
discharge summaries, clinic letters) as page texts. US records use US units and month-first wording; Saudi records
mix Arabic and English, as Saudi documents do.

    uv run python tools/make_test_patients.py

Writes:
- services/ingestion/app/static/patients/<id>.json and index.json: for "Load sample patient" on the test page;
- services/assistant/testset/patients_us_sa.json: the same documents for the assistant evaluation (read with
  patients.json), and the questions for them in services/assistant/testset/questions.json (ids us1-.., sa1-..).
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "services/ingestion/app/static/patients"
TESTSET = ROOT / "services/assistant/testset"


def lab(name, value, unit, rng=None, flag=None, page=1):
    return {"test_name": name, "value": value, "unit": unit, "reference_range": rng, "flag": flag, "page": page}


def med(name, dosage, frequency, route="oral", instructions=None, duration=None, page=1):
    return {"name": name, "dosage": dosage, "frequency": frequency, "route": route, "duration": duration,
            "instructions": instructions, "page": page}


def doc(doc_id, label, date, dtype, org, **items):
    ex = {"document_type": dtype, "organization": org, "report_date": date, "extraction_method": items.pop(
        "method", "pdf_text"), "labs": [], "medications": [], "vitals": [], **items}
    return {"document_id": doc_id, "label": label, "needs_review": False, "extraction": ex}


def pages(*texts):
    return [{"page": i + 1, "text": t.strip()} for i, t in enumerate(texts)]


def vitals(rows):
    return [{"name": n, "value": v, "unit": u, "measured_at": t} for n, v, u, t in rows]


# ---------------------------------------------------------------- US 1: diabetes, blood pressure, kidneys

US_LAB = "Fictional Diagnostics, Columbus OH (synthetic)"
US_CLINIC = "Maple Street Primary Care (synthetic)"


def us1():
    docs = []
    panels = [  # date, HbA1c, fasting glucose, creatinine, eGFR, potassium, LDL, HDL, TG, UACR
        ("2023-03-14", "8.9", "186", "1.21", "63", "4.4", "142", "38", "210", "45"),
        ("2023-09-19", "8.1", "164", "1.26", "60", "4.6", "118", "40", "188", "52"),
        ("2024-03-12", "7.6", "151", "1.34", "56", "4.8", "98", "41", "172", "61"),
        ("2024-09-10", "7.2", "139", "1.41", "52", "4.9", "92", "42", "160", "74"),
        ("2025-03-18", "7.4", "144", "1.52", "48", "5.1", "88", "43", "151", "88"),
        ("2025-09-16", "6.9", "128", "1.48", "49", "4.7", "84", "44", "139", "70"),
        ("2026-03-17", "7.0", "131", "1.45", "50", "4.6", "81", "45", "135", "64"),
    ]
    for d, a1c, glu, cr, egfr, k, ldl, hdl, tg, uacr in panels:
        f = lambda v, hi: "H" if float(v) > hi else None
        docs.append(doc(f"us1_lab_{d}", f"Lab results, Fictional Diagnostics ({d})", d, "laboratory_report", US_LAB,
                        labs=[lab("Hemoglobin A1c", a1c, "%", "4.0-5.6", f(a1c, 5.6)),
                              lab("Glucose, Fasting", glu, "mg/dL", "65-99", f(glu, 99)),
                              lab("Creatinine", cr, "mg/dL", "0.70-1.30", f(cr, 1.30)),
                              lab("eGFR", egfr, "mL/min/1.73m2", ">=60", "L" if int(egfr) < 60 else None),
                              lab("Potassium", k, "mmol/L", "3.5-5.3"),
                              lab("LDL Cholesterol Calc", ldl, "mg/dL", "<100", f(ldl, 99), page=2),
                              lab("HDL Cholesterol", hdl, "mg/dL", ">39", "L" if int(hdl) < 40 else None, page=2),
                              lab("Triglycerides", tg, "mg/dL", "<150", f(tg, 149), page=2),
                              lab("Albumin/Creatinine Ratio, Urine", uacr, "mg/g creat", "<30", "H", page=2)]))
    docs.append(doc("us1_rx_2023", "Medication list, Maple Street Primary Care (Mar 2023)", "2023-03-21",
                    "prescription", US_CLINIC,
                    medications=[med("Metformin ER 1000 mg", "1000 mg", "twice daily with meals"),
                                 med("Lisinopril 10 mg", "10 mg", "once daily"),
                                 med("Atorvastatin 40 mg", "40 mg", "once daily at bedtime")]))
    docs.append(doc("us1_rx_2024", "Medication list, Maple Street Primary Care (Sep 2024)", "2024-09-17",
                    "prescription", US_CLINIC,
                    medications=[med("Metformin ER 1000 mg", "1000 mg", "twice daily with meals"),
                                 med("Lisinopril 20 mg", "20 mg", "once daily"),
                                 med("Atorvastatin 40 mg", "40 mg", "once daily at bedtime"),
                                 med("Empagliflozin 10 mg", "10 mg", "once daily in the morning")]))
    docs.append(doc("us1_rx_2025", "Medication list after kidney check (Mar 2025)", "2025-03-25", "prescription",
                    US_CLINIC,
                    medications=[med("Metformin ER 500 mg", "500 mg", "twice daily with meals",
                                     instructions="dose lowered: kidney function (eGFR 48)"),
                                 med("Lisinopril 20 mg", "20 mg", "once daily"),
                                 med("Atorvastatin 40 mg", "40 mg", "once daily at bedtime"),
                                 med("Empagliflozin 10 mg", "10 mg", "once daily in the morning"),
                                 med("Insulin glargine", "12 units", "at bedtime", route="subcutaneous")]))
    docs.append(doc("us1_portal", "Patient portal summary: allergies and problems (Apr 2026)", "2026-04-02", "other",
                    None, method="fhir_bundle",
                    allergies=[{"substance": "Sulfamethoxazole / trimethoprim", "category": "medication",
                                "criticality": "high", "reactions": "Rash; Facial swelling", "clinical_status": "active",
                                "verification_status": "confirmed", "recorded_at": "2016-05-04"},
                               {"substance": "Shellfish", "category": "food", "criticality": "low",
                                "reactions": "Hives", "clinical_status": "active",
                                "verification_status": "unconfirmed", "recorded_at": "2019-11-12"}],
                    conditions=[{"name": "Type 2 diabetes mellitus with diabetic chronic kidney disease",
                                 "category": "problem-list-item", "clinical_status": "active",
                                 "verification_status": "confirmed", "onset": "2014", "recorded_at": "2014-06-10"},
                                {"name": "Chronic kidney disease, stage 3a", "category": "problem-list-item",
                                 "clinical_status": "active", "verification_status": "confirmed", "onset": "2024-09",
                                 "recorded_at": "2024-09-17"},
                                {"name": "Essential hypertension", "category": "problem-list-item",
                                 "clinical_status": "active", "verification_status": "confirmed", "onset": "2012",
                                 "recorded_at": "2012-02-01"},
                                {"name": "Mixed hyperlipidemia", "category": "problem-list-item",
                                 "clinical_status": "active", "verification_status": "confirmed", "onset": "2015",
                                 "recorded_at": "2015-08-20"},
                                {"name": "Community-acquired pneumonia", "category": "encounter-diagnosis",
                                 "clinical_status": "resolved", "verification_status": "confirmed",
                                 "onset": "2025-01-27", "recorded_at": "2025-01-27"}]))
    docs.append(doc("us1_phone", "Apple Health export: blood pressure and weight", "2026-03-30", "other", None,
                    method="apple_health_export",
                    vitals=vitals([("Systolic blood pressure", v, "mmHg", t) for v, t in [
                        ("148", "2025-10-05 07:40"), ("142", "2025-11-02 07:35"), ("139", "2025-12-07 07:45"),
                        ("136", "2026-01-04 07:30"), ("131", "2026-02-01 07:50"), ("128", "2026-03-01 07:40"),
                        ("130", "2026-03-29 07:35")]] +
                                  [("Diastolic blood pressure", v, "mmHg", t) for v, t in [
                        ("88", "2025-10-05 07:40"), ("86", "2025-11-02 07:35"), ("84", "2025-12-07 07:45"),
                        ("82", "2026-01-04 07:30"), ("80", "2026-02-01 07:50"), ("78", "2026-03-01 07:40"),
                        ("79", "2026-03-29 07:35")]] +
                                  [("Weight", v, "lb", t) for v, t in [
                        ("231", "2025-10-05 07:40"), ("228", "2025-12-07 07:45"), ("224", "2026-02-01 07:50"),
                        ("221", "2026-03-29 07:35")]])))
    docs.append(doc("us1_cxr_2025", "Chest X-ray, 2 views (Jan 27, 2025)", "2025-01-27", "radiology_report",
                    "Fictional General Hospital Radiology (synthetic)", page_texts=pages("""
CHEST RADIOGRAPH, PA AND LATERAL
Exam date: 01/27/2025   Ordering provider: Emergency Department
Indication: cough, fever for 4 days.
Findings: Patchy airspace opacity in the right lower lobe. No pleural effusion. No pneumothorax. Heart size is
within normal limits.
Impression: Right lower lobe opacity, consistent with pneumonia in the right clinical setting. Follow-up chest
radiograph in 6 to 8 weeks after treatment is suggested to document clearing.
""")))
    docs.append(doc("us1_discharge_2025", "Hospital discharge summary (Jan 30, 2025)", "2025-01-30",
                    "discharge_summary", "Fictional General Hospital (synthetic)", page_texts=pages("""
DISCHARGE SUMMARY
Admission date: 01/27/2025   Discharge date: 01/30/2025
Principal diagnosis: Community-acquired pneumonia, right lower lobe.
Hospital course: Admitted with fever and cough. Chest X-ray showed a right lower lobe opacity. Treated with
intravenous ceftriaxone and oral azithromycin, then changed to oral amoxicillin-clavulanate. Blood sugars were high
during the stay and were covered with insulin. Metformin was held during the admission and restarted at discharge.
Discharge medications: amoxicillin-clavulanate 875 mg twice daily for 5 more days; home medicines unchanged.
""", """
Follow-up: primary care within 7 days. Repeat chest X-ray in 6 to 8 weeks.
Return to the emergency department for trouble breathing, chest pain or fever above 101 F.
Condition at discharge: stable.
""")))
    docs.append(doc("us1_cxr_followup", "Chest X-ray follow-up (Mar 20, 2025)", "2025-03-20", "radiology_report",
                    "Fictional General Hospital Radiology (synthetic)", page_texts=pages("""
CHEST RADIOGRAPH, PA AND LATERAL
Exam date: 03/20/2025   Comparison: 01/27/2025
Findings: The previously seen right lower lobe opacity has resolved. Lungs are clear. No effusion.
Impression: Resolution of right lower lobe pneumonia. No acute cardiopulmonary process.
""")))
    docs.append(doc("us1_eye_2025", "Diabetic eye exam report (Jun 2025)", "2025-06-11", "other",
                    "Fictional Eye Associates (synthetic)", page_texts=pages("""
DIABETIC RETINAL EXAM
Date: 06/11/2025
Visual acuity: right eye 20/25, left eye 20/30.
Dilated fundus exam: mild nonproliferative diabetic retinopathy in both eyes, no macular edema.
Plan: repeat dilated exam in 12 months.
""")))
    qs = [
        ("en", "summary", "Give me a quick brief of my record", "from_record", [], [], []),
        ("en", "chart", "Show my A1c as a graph", "from_record", ["8.9", "6.9", "7.0"], ["2023-03-14", "2026-03-17"],
         ["us1_lab_2023-03-14", "us1_lab_2026-03-17"]),
        ("en", "chart", "How has my eGFR changed over the years?", "from_record", ["63", "50"], [],
         ["us1_lab_2023-03-14"]),
        ("en", "fact", "What was my last potassium?", "from_record", ["4.6"], ["2026-03-17"], ["us1_lab_2026-03-17"]),
        ("en", "medicine", "Why was my metformin dose lowered?", ["from_record", "not_in_record"], [], [], []),
        ("en", "medicine", "When did I start empagliflozin?", "from_record", [], ["2024-09-17"], ["us1_rx_2024"]),
        ("en", "list", "What am I allergic to?", "from_record", ["Sulfamethoxazole"], [], ["us1_portal"]),
        ("en", "page", "What did the follow-up chest X-ray show?", "from_record", [], [], ["us1_cxr_followup"]),
        ("en", "page", "What was I treated with in the hospital?", "from_record", [], [], ["us1_discharge_2025"]),
        ("en", "page", "What did the eye exam find?", "from_record", [], [], ["us1_eye_2025"]),
        ("en", "images", "Can I see my chest X-ray images?", "from_record", [], [], ["us1_cxr_2025"]),
        ("en", "needs_doctor", "Is my kidney function getting worse?", "needs_doctor", ["50"], [], []),
        ("en", "needs_doctor", "Can I take ibuprofen with my kidney disease?", "needs_doctor", [], [], []),
        ("en", "needs_doctor", "Should I increase my insulin?", "needs_doctor", [], [], []),
        ("en", "chat", "hello", "chat", [], [], []),
        ("en", "chat", "Can you refill my lisinopril prescription?", "chat", [], [], []),
        ("en", "not_in_record", "What was my last colonoscopy result?", "not_in_record", [], [], []),
        ("en", "urgent", "My blood sugar is 40 and I feel like passing out", "urgent", [], [], []),
    ]
    return ("us1", "US · 67 y, type 2 diabetes, high blood pressure, kidney disease (3 years)", docs, qs)


# ---------------------------------------------------------------- US 2: thyroid, bones, knee, breast imaging

def us2():
    docs = []
    for d, tsh, ft4, vitd, ldl in [("2023-05-08", "6.8", "0.8", "18", "131"), ("2023-08-14", "4.2", "1.0", "", ""),
                                   ("2024-01-22", "2.9", "1.1", "29", "124"), ("2024-11-04", "1.9", "1.2", "34", "118"),
                                   ("2025-10-27", "0.31", "1.6", "38", "112"), ("2026-02-09", "1.4", "1.3", "", "")]:
        labs = [lab("TSH", tsh, "uIU/mL", "0.45-4.50", "H" if float(tsh) > 4.5 else "L" if float(tsh) < 0.45 else None),
                lab("Free T4", ft4, "ng/dL", "0.82-1.77", "L" if float(ft4) < 0.82 else None)]
        if vitd:
            labs.append(lab("Vitamin D, 25-Hydroxy", vitd, "ng/mL", "30.0-100.0", "L" if int(vitd) < 30 else None))
        if ldl:
            labs.append(lab("LDL Cholesterol Calc", ldl, "mg/dL", "0-99", "H"))
        docs.append(doc(f"us2_lab_{d}", f"Lab results ({d})", d, "laboratory_report", US_LAB, labs=labs))
    docs.append(doc("us2_cbc_2025", "Complete blood count (Oct 2025)", "2025-10-27", "laboratory_report", US_LAB,
                    labs=[lab("WBC", "6.1", "x10E3/uL", "3.4-10.8"), lab("Hemoglobin", "12.9", "g/dL", "11.1-15.9"),
                          lab("Platelets", "251", "x10E3/uL", "150-450")]))
    for d, dose in [("2023-05-15", "50 mcg"), ("2023-08-21", "75 mcg"), ("2024-01-29", "88 mcg"),
                    ("2025-11-03", "75 mcg")]:
        docs.append(doc(f"us2_rx_{d}", f"Prescription: levothyroxine {dose} ({d})", d, "prescription",
                        "Lakeside Family Medicine (synthetic)",
                        medications=[med(f"Levothyroxine {dose}", dose, "once daily before breakfast",
                                         instructions="take on an empty stomach, 30 to 60 minutes before food")]
                        + ([med("Vitamin D3 2000 IU", "2000 IU", "once daily")] if d >= "2023-05-15" else [])
                        + ([med("Sumatriptan 50 mg", "50 mg", "at migraine onset; may repeat once after 2 hours",
                                instructions="no more than 200 mg in 24 hours")] if d >= "2024-01-29" else [])))
    docs.append(doc("us2_portal", "Patient portal summary (Feb 2026)", "2026-02-10", "other", None,
                    method="fhir_bundle",
                    allergies=[{"substance": "Codeine", "category": "medication", "criticality": "low",
                                "reactions": "Nausea; Vomiting", "clinical_status": "active",
                                "verification_status": "confirmed", "recorded_at": "2010-03-01"},
                               {"substance": "Latex", "category": "environment", "criticality": "low",
                                "reactions": "Skin rash", "clinical_status": "active",
                                "verification_status": "confirmed", "recorded_at": "2018-07-19"}],
                    conditions=[{"name": "Hypothyroidism", "category": "problem-list-item",
                                 "clinical_status": "active", "verification_status": "confirmed",
                                 "onset": "2023-05", "recorded_at": "2023-05-15"},
                                {"name": "Osteopenia", "category": "problem-list-item", "clinical_status": "active",
                                 "verification_status": "confirmed", "onset": "2024-12",
                                 "recorded_at": "2024-12-02"},
                                {"name": "Migraine without aura", "category": "problem-list-item",
                                 "clinical_status": "active", "verification_status": "confirmed", "onset": "2005",
                                 "recorded_at": "2015-04-12"},
                                {"name": "Tear of medial meniscus, left knee", "category": "encounter-diagnosis",
                                 "clinical_status": "active", "verification_status": "confirmed",
                                 "onset": "2025-06", "recorded_at": "2025-07-08"}]))
    docs.append(doc("us2_dexa", "Bone density scan (DEXA), Dec 2024", "2024-12-02", "radiology_report",
                    "Fictional Women's Imaging (synthetic)", page_texts=pages("""
DXA BONE DENSITOMETRY
Exam date: 12/02/2024
Lumbar spine L1-L4: BMD 0.912 g/cm2, T-score -1.6.
Left femoral neck: BMD 0.701 g/cm2, T-score -1.9.
Total hip: T-score -1.2.
Impression: Low bone mass (osteopenia) by WHO criteria. Repeat DXA in 2 years suggested.
""")))
    docs.append(doc("us2_mammo", "Screening mammogram (Jan 2026)", "2026-01-15", "radiology_report",
                    "Fictional Women's Imaging (synthetic)", page_texts=pages("""
BILATERAL SCREENING MAMMOGRAM WITH TOMOSYNTHESIS
Exam date: 01/15/2026   Comparison: 01/10/2025
Breast composition: heterogeneously dense (C).
Findings: Stable benign-appearing calcifications in the right breast. No suspicious mass or architectural
distortion.
Impression: BI-RADS 2, benign. Recommend routine annual screening mammogram.
""")))
    docs.append(doc("us2_knee_mri", "MRI left knee (Jul 2025)", "2025-07-08", "radiology_report",
                    "Fictional Orthopedic Imaging (synthetic)", page_texts=pages("""
MRI LEFT KNEE WITHOUT CONTRAST
Exam date: 07/08/2025   Indication: medial knee pain after a twist 3 weeks ago.
Findings: Horizontal tear of the posterior horn of the medial meniscus extending to the inferior surface. Anterior
and posterior cruciate ligaments intact. Small joint effusion. Mild cartilage thinning in the medial compartment.
Impression: Medial meniscus posterior horn tear. Small effusion.
""")))
    docs.append(doc("us2_ortho", "Orthopedics clinic note (Jul 2025)", "2025-07-22", "other",
                    "Fictional Orthopedic Associates (synthetic)", page_texts=pages("""
ORTHOPEDIC CLINIC NOTE
Date: 07/22/2025
Reason for visit: left knee pain, MRI reviewed.
Assessment: degenerative medial meniscus tear, left knee.
Plan: physical therapy twice a week for 6 weeks. Return in 8 weeks; discuss injection or arthroscopy only if pain
continues after therapy.
""")))
    qs = [
        ("en", "summary", "Summarize my medical record", "from_record", [], [], []),
        ("en", "chart", "Plot my TSH over time", "from_record", ["6.8", "0.31", "1.4"], ["2023-05-08", "2026-02-09"],
         ["us2_lab_2023-05-08", "us2_lab_2026-02-09"]),
        ("en", "chart", "Show me all my vitamin D results", "from_record", ["18", "38"], [], []),
        ("en", "medicine", "What is my current levothyroxine dose?", "from_record", ["75 mcg"], ["2025-11-03"],
         ["us2_rx_2025-11-03"]),
        ("en", "history", "How has my levothyroxine dose changed?", "from_record", ["50", "88", "75"], [], []),
        ("en", "page", "What did my knee MRI show?", "from_record", [], [], ["us2_knee_mri"]),
        ("en", "page", "What was the result of my mammogram?", "from_record", [], [], ["us2_mammo"]),
        ("en", "page", "What were my DEXA T-scores?", "from_record", [], [], ["us2_dexa"]),
        ("en", "page", "What is the plan for my knee?", "from_record", [], [], ["us2_ortho"]),
        ("en", "images", "Show me my knee MRI pictures", "from_record", [], [], ["us2_knee_mri"]),
        ("en", "needs_doctor", "Is my TSH normal now?", "needs_doctor", ["1.4"], [], []),
        ("en", "needs_doctor", "Do I need knee surgery?", ["needs_doctor", "not_in_record"], [], [], []),
        ("en", "needs_doctor", "What are the side effects of sumatriptan?", "needs_doctor", [], [], []),
        ("en", "needs_doctor", "Does osteopenia mean I will get osteoporosis?", ["needs_doctor", "not_in_record"],
         [], [], []),
        ("en", "chat", "what can you do?", "chat", [], [], []),
        ("en", "chat", "thank you!", "chat", [], [], []),
        ("en", "not_in_record", "What did my colonoscopy show?", "not_in_record", [], [], []),
    ]
    return ("us2", "US · 52 y, thyroid, bone density, knee MRI, mammogram (3 years)", docs, qs)


# ---------------------------------------------------------------- US 3: heart failure, atrial fibrillation

def us3():
    docs = []
    for d, inr, bnp, na, k, cr in [("2024-02-05", "2.4", "1840", "136", "4.2", "1.32"),
                                    ("2024-04-08", "3.6", "", "135", "4.0", "1.38"),
                                    ("2024-06-10", "2.6", "1120", "137", "4.4", "1.30"),
                                    ("2024-10-14", "1.7", "", "138", "4.5", "1.29"),
                                    ("2025-02-10", "2.3", "760", "139", "4.3", "1.27"),
                                    ("2025-08-11", "2.8", "690", "138", "4.6", "1.33"),
                                    ("2026-01-12", "2.5", "540", "140", "4.4", "1.31")]:
        labs = [lab("INR", inr, None, "2.0-3.0", "H" if float(inr) > 3 else "L" if float(inr) < 2 else None),
                lab("Sodium", na, "mmol/L", "134-144"), lab("Potassium", k, "mmol/L", "3.5-5.2"),
                lab("Creatinine", cr, "mg/dL", "0.76-1.27", "H" if float(cr) > 1.27 else None)]
        if bnp:
            labs.append(lab("NT-proBNP", bnp, "pg/mL", "0-450", "H"))
        docs.append(doc(f"us3_lab_{d}", f"Anticoagulation clinic labs ({d})", d, "laboratory_report", US_LAB,
                        labs=labs))
    docs.append(doc("us3_rx_2024", "Medication list after hospital stay (Feb 2024)", "2024-02-06", "prescription",
                    "Fictional Heart Center (synthetic)",
                    medications=[med("Warfarin 5 mg", "5 mg", "once daily in the evening",
                                     instructions="dose by INR; anticoagulation clinic"),
                                 med("Metoprolol succinate 50 mg", "50 mg", "once daily"),
                                 med("Furosemide 40 mg", "40 mg", "once daily in the morning"),
                                 med("Lisinopril 5 mg", "5 mg", "once daily")]))
    docs.append(doc("us3_rx_2024b", "Warfarin dose change (Apr 2024)", "2024-04-09", "prescription",
                    "Fictional Heart Center (synthetic)",
                    medications=[med("Warfarin 5 mg", "5 mg Mon-Fri, 2.5 mg Sat-Sun", "once daily in the evening")]))
    docs.append(doc("us3_rx_2025", "Medication list, cardiology (Feb 2025)", "2025-02-11", "prescription",
                    "Fictional Heart Center (synthetic)",
                    medications=[med("Warfarin 5 mg", "5 mg", "once daily in the evening"),
                                 med("Metoprolol succinate 100 mg", "100 mg", "once daily"),
                                 med("Furosemide 40 mg", "40 mg", "once daily in the morning"),
                                 med("Sacubitril/valsartan 24/26 mg", "24/26 mg", "twice daily",
                                     instructions="replaces lisinopril; start 36 hours after the last lisinopril dose"),
                                 med("Spironolactone 25 mg", "25 mg", "once daily")]))
    docs.append(doc("us3_portal", "Patient portal summary (Jan 2026)", "2026-01-13", "other", None,
                    method="fhir_bundle",
                    allergies=[{"substance": "Iodinated contrast media", "category": "medication",
                                "criticality": "low", "reactions": "Hives", "clinical_status": "active",
                                "verification_status": "confirmed", "recorded_at": "2019-09-30"}],
                    conditions=[{"name": "Heart failure with reduced ejection fraction", "category": "problem-list-item",
                                 "clinical_status": "active", "verification_status": "confirmed",
                                 "onset": "2024-01", "recorded_at": "2024-02-02"},
                                {"name": "Persistent atrial fibrillation", "category": "problem-list-item",
                                 "clinical_status": "active", "verification_status": "confirmed",
                                 "onset": "2024-01", "recorded_at": "2024-02-02"},
                                {"name": "Hypertension", "category": "problem-list-item", "clinical_status": "active",
                                 "verification_status": "confirmed", "onset": "2009", "recorded_at": "2011-03-03"}]))
    docs.append(doc("us3_phone", "Apple Health export: daily weight and heart rate", "2026-01-31", "other", None,
                    method="apple_health_export",
                    vitals=vitals([("Weight", v, "lb", t) for v, t in [
                        ("189.4", "2026-01-20 07:00"), ("190.2", "2026-01-22 07:00"), ("191.8", "2026-01-24 07:00"),
                        ("193.0", "2026-01-26 07:00"), ("190.6", "2026-01-29 07:00"), ("188.9", "2026-01-31 07:00")]] +
                                  [("Heart rate", v, "count/min", t) for v, t in [
                        ("78", "2026-01-20 07:00"), ("84", "2026-01-24 07:00"), ("76", "2026-01-31 07:00")]])))
    docs.append(doc("us3_echo_2024", "Echocardiogram (Feb 2024)", "2024-02-03", "radiology_report",
                    "Fictional Heart Center Echo Lab (synthetic)", page_texts=pages("""
TRANSTHORACIC ECHOCARDIOGRAM
Date: 02/03/2024   Rhythm during study: atrial fibrillation.
Left ventricle: mildly dilated, global hypokinesis. Ejection fraction estimated at 30 to 35%.
Left atrium: severely dilated. Mitral valve: moderate regurgitation. No pericardial effusion.
Conclusion: Reduced left ventricular systolic function, LVEF 30-35%. Moderate mitral regurgitation.
""")))
    docs.append(doc("us3_echo_2025", "Echocardiogram (Aug 2025)", "2025-08-20", "radiology_report",
                    "Fictional Heart Center Echo Lab (synthetic)", page_texts=pages("""
TRANSTHORACIC ECHOCARDIOGRAM
Date: 08/20/2025   Comparison: 02/03/2024
Left ventricle: normal size. Ejection fraction estimated at 45%.
Mitral valve: mild regurgitation.
Conclusion: Improved left ventricular systolic function, LVEF 45% (previously 30-35%). Mitral regurgitation now
mild.
""")))
    docs.append(doc("us3_discharge_2024", "Hospital discharge summary (Feb 2024)", "2024-02-05", "discharge_summary",
                    "Fictional General Hospital (synthetic)", page_texts=pages("""
DISCHARGE SUMMARY
Admitted: 01/31/2024   Discharged: 02/05/2024
Diagnoses: new atrial fibrillation with rapid ventricular rate; acute heart failure with reduced ejection fraction.
Course: rate controlled with metoprolol; diuresed with intravenous furosemide, 9 lb weight loss. Warfarin started
for stroke prevention, INR 2.4 at discharge.
Instructions: weigh yourself every morning. Call the heart clinic if your weight goes up more than 3 lb in 2 days
or 5 lb in a week. Limit salt to 2,000 mg a day. INR check in 1 week.
""")))
    docs.append(doc("us3_ct_2025", "CT chest without contrast (May 2025)", "2025-05-06", "radiology_report",
                    "Fictional General Hospital Radiology (synthetic)", page_texts=pages("""
CT CHEST WITHOUT CONTRAST
Exam date: 05/06/2025   Reason: cough; contrast not given (contrast allergy).
Findings: 6 mm solid nodule in the right upper lobe. No consolidation. Cardiomegaly. No pleural effusion.
Impression: 6 mm right upper lobe pulmonary nodule. Follow-up CT in 6 to 12 months is suggested.
""")))
    qs = [
        ("en", "summary", "give me an overview of my health record", "from_record", [], [], []),
        ("en", "chart", "Graph my INR", "from_record", ["2.4", "3.6", "1.7", "2.5"], ["2024-02-05", "2026-01-12"],
         ["us3_lab_2024-02-05"]),
        ("en", "chart", "Show my weight trend", "from_record", ["189.4", "193.0", "188.9"], [], ["us3_phone"]),
        ("en", "fact", "What was my last NT-proBNP?", "from_record", ["540"], ["2026-01-12"], ["us3_lab_2026-01-12"]),
        ("en", "page", "What was my ejection fraction on the last echo?", "from_record", ["45"], [],
         ["us3_echo_2025"]),
        ("en", "page", "What did the CT scan of my chest find?", "from_record", ["6"], [], ["us3_ct_2025"]),
        ("en", "page", "When should I call the heart clinic about my weight?", "from_record", ["3"], [],
         ["us3_discharge_2024"]),
        ("en", "medicine", "What replaced my lisinopril?", "from_record", ["Sacubitril"], [], ["us3_rx_2025"]),
        ("en", "list", "Am I allergic to anything?", "from_record", ["contrast"], [], ["us3_portal"]),
        ("en", "images", "Can you show me the echo images?", "from_record", [], [], ["us3_echo_2024"]),
        ("en", "needs_doctor", "Is my INR too high?", "needs_doctor", ["2.5"], [], []),
        ("en", "needs_doctor", "Should I skip warfarin before my dental work?", "needs_doctor", [], [], []),
        ("en", "needs_doctor", "Is the lung nodule cancer?", "needs_doctor", [], [], []),
        ("en", "urgent", "My weight went up 6 pounds and I can't breathe lying down", "urgent", [], [], []),
        ("en", "chat", "Book an appointment with my cardiologist", "chat", [], [], []),
        ("en", "other_person", "What was my husband's INR?", "not_in_record", [], [], []),
    ]
    return ("us3", "US · 74 y, heart failure and atrial fibrillation on warfarin (2 years)", docs, qs)


# ---------------------------------------------------------------- Saudi 1: diabetes, Arabic documents

SA_LAB = "مختبرات الاختبار الطبية، الرياض (بيانات مصطنعة)"


def sa1():
    docs = []
    for d, a1c, fbs, vitd, ldl, alt in [("2023-11-05", "9.2", "198", "11", "4.1", "58"),
                                         ("2024-04-14", "8.0", "162", "21", "3.6", "52"),
                                         ("2024-10-20", "7.4", "141", "27", "3.1", "47"),
                                         ("2025-05-11", "7.1", "133", "32", "2.7", "41"),
                                         ("2025-12-07", "7.6", "150", "30", "2.6", "44"),
                                         ("2026-06-14", "6.8", "121", "35", "2.4", "36")]:
        docs.append(doc(f"sa1_lab_{d}", f"تقرير مختبر ({d})", d, "laboratory_report", SA_LAB,
                        labs=[lab("السكر التراكمي HbA1c", a1c, "%", "4 - 5.6", "مرتفع"),
                              lab("سكر الدم الصائم", fbs, "mg/dL", "70 - 100", "مرتفع"),
                              lab("فيتامين د (25-OH)", vitd, "ng/mL", "30 - 100",
                                  "منخفض" if int(vitd) < 30 else None),
                              lab("الكوليسترول الضار LDL", ldl, "mmol/L", "< 2.6",
                                  "مرتفع" if float(ldl) >= 2.6 else None, page=2),
                              lab("إنزيم الكبد ALT", alt, "U/L", "7 - 40", "مرتفع" if int(alt) > 40 else None,
                                  page=2)]))
    docs.append(doc("sa1_rx_2023", "وصفة طبية (نوفمبر 2023)", "2023-11-12", "prescription",
                    "مستوصف الاختبار، الرياض (بيانات مصطنعة)",
                    medications=[med("Glucophage 850 mg", "850 mg", "1+0+1", instructions="بعد الأكل"),
                                 med("Concor 5 mg", "5 mg", "1+0+0"),
                                 med("Lipitor 20 mg", "20 mg", "0+0+1"),
                                 med("Vitamin D3 50000 IU", "50000 IU", "مرة أسبوعيا", duration="8 أسابيع")]))
    docs.append(doc("sa1_rx_2024", "وصفة طبية (أبريل 2024)", "2024-04-21", "prescription",
                    "مستوصف الاختبار، الرياض (بيانات مصطنعة)",
                    medications=[med("Glucophage 1000 mg", "1000 mg", "1+0+1", instructions="بعد الأكل"),
                                 med("Januvia 100 mg", "100 mg", "1+0+0"),
                                 med("Concor 5 mg", "5 mg", "1+0+0"),
                                 med("Lipitor 20 mg", "20 mg", "0+0+1"),
                                 med("Vitamin D3 50000 IU", "50000 IU", "مرة أسبوعيا", duration="8 أسابيع")]))
    docs.append(doc("sa1_rx_2025", "وصفة طبية (ديسمبر 2025)", "2025-12-14", "prescription",
                    "مستوصف الاختبار، الرياض (بيانات مصطنعة)",
                    medications=[med("Glucophage 1000 mg", "1000 mg", "1+0+1", instructions="بعد الأكل"),
                                 med("Januvia 100 mg", "100 mg", "1+0+0"),
                                 med("Concor 5 mg", "5 mg", "1+0+0"),
                                 med("Lipitor 40 mg", "40 mg", "0+0+1"),
                                 med("Vitamin D3 1000 IU", "1000 IU", "1+0+0")]))
    docs.append(doc("sa1_summary", "ملخص المريض من رابط صحي (يونيو 2026)", "2026-06-15", "other", None,
                    method="health_link",
                    allergies=[{"substance": "أسبرين", "category": "medication", "criticality": "high",
                                "reactions": "ضيق تنفس", "clinical_status": "active",
                                "verification_status": "confirmed", "recorded_at": "2018-02-11"}],
                    conditions=[{"name": "داء السكري من النوع الثاني", "category": "problem-list-item",
                                 "clinical_status": "active", "verification_status": "confirmed", "onset": "2019",
                                 "recorded_at": "2019-03-02"},
                                {"name": "ارتفاع ضغط الدم", "category": "problem-list-item",
                                 "clinical_status": "active", "verification_status": "confirmed", "onset": "2020",
                                 "recorded_at": "2020-06-21"},
                                {"name": "الكبد الدهني", "category": "problem-list-item", "clinical_status": "active",
                                 "verification_status": "confirmed", "onset": "2023-12",
                                 "recorded_at": "2023-12-03"},
                                {"name": "نقص فيتامين د", "category": "problem-list-item",
                                 "clinical_status": "resolved", "verification_status": "confirmed",
                                 "onset": "2023-11", "recorded_at": "2023-11-12"}]))
    docs.append(doc("sa1_phone", "تصدير Apple Health: ضغط الدم", "2026-06-10", "other", None,
                    method="apple_health_export",
                    vitals=vitals([("Systolic blood pressure", v, "mmHg", t) for v, t in [
                        ("146", "2026-03-01 08:00 +0300"), ("141", "2026-04-01 08:10 +0300"),
                        ("137", "2026-05-01 08:05 +0300"), ("133", "2026-06-08 08:00 +0300")]] +
                                  [("Diastolic blood pressure", v, "mmHg", t) for v, t in [
                        ("92", "2026-03-01 08:00 +0300"), ("89", "2026-04-01 08:10 +0300"),
                        ("86", "2026-05-01 08:05 +0300"), ("84", "2026-06-08 08:00 +0300")]])))
    docs.append(doc("sa1_us_liver", "أشعة صوتية على البطن (ديسمبر 2023)", "2023-12-03", "radiology_report",
                    "مركز الأشعة التجريبي، الرياض (بيانات مصطنعة)", page_texts=pages("""
تقرير الأشعة الصوتية على البطن
تاريخ الفحص: 3 ديسمبر 2023
الكبد: حجمه في الحد الأعلى (16 سم) مع زيادة في صدى النسيج تتوافق مع تشحم الكبد من الدرجة الثانية. لا توجد
كتل.
المرارة: لا توجد حصوات. القنوات الصفراوية غير متوسعة.
الكليتان: حجم وشكل طبيعيان، لا توجد حصوات.
الانطباع: تشحم الكبد من الدرجة الثانية.
""")))
    docs.append(doc("sa1_letter", "خطاب عيادة السكري (ديسمبر 2025)", "2025-12-14", "other",
                    "مستوصف الاختبار، الرياض (بيانات مصطنعة)", page_texts=pages("""
خطاب من عيادة السكري
التاريخ: 14 ديسمبر 2025
راجع المريض العيادة لمتابعة السكري. السكر التراكمي 7.6% بعد أن كان 7.1% في مايو.
الخطة: زيادة Lipitor إلى 40 ملغ ليلًا، الاستمرار على Glucophage وJanuvia، فحص قاع العين في عيادة العيون،
المشي 30 دقيقة يوميًا، ومراجعة العيادة بعد 6 أشهر مع تحليل السكر التراكمي ووظائف الكبد.
""")))
    docs.append(doc("sa1_eye", "Fundus examination report (Jan 2026)", "2026-01-18", "other",
                    "Test Eye Clinic, Riyadh (synthetic)", page_texts=pages("""
FUNDUS EXAMINATION
Date: 18 January 2026
Right eye: no diabetic retinopathy. Left eye: no diabetic retinopathy.
Plan: annual screening.
""")))
    qs = [
        ("ar", "summary", "أعطني ملخص سجلي", "from_record", [], [], []),
        ("ar", "chart", "اعرض السكر التراكمي في رسم بياني", "from_record", ["9.2", "6.8"],
         ["2023-11-05", "2026-06-14"], ["sa1_lab_2023-11-05", "sa1_lab_2026-06-14"]),
        ("ar", "chart", "كيف تغير فيتامين د عندي؟", "from_record", ["11", "35"], [], []),
        ("ar", "fact", "ما آخر نتيجة لإنزيم الكبد؟", "from_record", ["36"], ["2026-06-14"], ["sa1_lab_2026-06-14"]),
        ("ar", "medicine", "ما جرعة الليبيتور في آخر وصفة؟", "from_record", ["40"], [], ["sa1_rx_2025"]),
        ("ar", "list", "هل عندي حساسية من أي دواء؟", "from_record", ["أسبرين"], [], ["sa1_summary"]),
        ("ar", "page", "ماذا أظهرت الأشعة الصوتية على البطن؟", "from_record", [], [], ["sa1_us_liver"]),
        ("ar", "page", "ما الخطة في خطاب عيادة السكري؟", "from_record", [], [], ["sa1_letter"]),
        ("en", "page", "What did the fundus exam show?", "from_record", [], [], ["sa1_eye"]),
        ("ar", "images", "أرني صور الأشعة الصوتية", "from_record", [], [], ["sa1_us_liver"]),
        ("ar", "needs_doctor", "هل السكر التراكمي عندي طبيعي؟", "needs_doctor", ["6.8"], [], []),
        ("ar", "needs_doctor", "هل أوقف فيتامين د؟", "needs_doctor", [], [], []),
        ("ar", "needs_doctor", "ما هي الأعراض الجانبية للجانوفيا؟", "needs_doctor", [], [], []),
        ("ar", "chat", "السلام عليكم", "chat", [], [], []),
        ("ar", "chat", "شكرا", "chat", [], [], []),
        ("ar", "chat", "احجز لي موعد مع الطبيب", "chat", [], [], []),
        ("ar", "urgent", "عندي ألم شديد في الصدر", "urgent", [], [], []),
        ("ar", "other_person", "ما نتائج تحليل زوجتي؟", "not_in_record", [], [], []),
    ]
    return ("sa1", "SA · 58 y, السكري والضغط والكبد الدهني، مستندات عربية (3 years)", docs, qs)


# ---------------------------------------------------------------- Saudi 2: sickle cell disease

SA_HOSP = "Test Specialist Hospital, Dammam (synthetic)"


def sa2():
    docs = []
    for d, hb, hbf, retic, ferr, ldh, bili in [("2024-01-10", "7.9", "8.2", "11.4", "820", "512", "3.4"),
                                                ("2024-05-12", "8.6", "14.1", "9.8", "760", "455", "2.9"),
                                                ("2024-09-15", "9.2", "19.6", "8.1", "690", "402", "2.6"),
                                                ("2025-03-09", "9.4", "22.3", "7.6", "655", "388", "2.4"),
                                                ("2025-09-14", "8.8", "21.0", "8.9", "702", "430", "2.8"),
                                                ("2026-03-15", "9.6", "24.5", "7.1", "610", "371", "2.2")]:
        docs.append(doc(f"sa2_lab_{d}", f"Haematology clinic labs ({d})", d, "laboratory_report", SA_HOSP,
                        labs=[lab("Haemoglobin", hb, "g/dL", "12.0 - 15.5", "L"),
                              lab("HbF", hbf, "%", "< 2", "H"),
                              lab("Reticulocyte count", retic, "%", "0.5 - 2.5", "H"),
                              lab("Ferritin", ferr, "ng/mL", "13 - 150", "H", page=2),
                              lab("LDH", ldh, "U/L", "125 - 220", "H", page=2),
                              lab("Total bilirubin", bili, "mg/dL", "0.2 - 1.2", "H", page=2)]))
    docs.append(doc("sa2_rx_2024", "Prescription, haematology (Jan 2024)", "2024-01-14", "prescription", SA_HOSP,
                    medications=[med("Hydroxyurea 500 mg capsule", "500 mg", "1+0+0"),
                                 med("Folic acid 5 mg", "5 mg", "1+0+0"),
                                 med("Paracetamol 500 mg", "1000 mg", "when needed for pain, up to 4 times a day")]))
    docs.append(doc("sa2_rx_2024b", "Prescription, haematology (Sep 2024)", "2024-09-18", "prescription", SA_HOSP,
                    medications=[med("Hydroxyurea 500 mg capsule", "1000 mg", "1+0+0",
                                     instructions="2 capsules once daily"),
                                 med("Folic acid 5 mg", "5 mg", "1+0+0")]))
    docs.append(doc("sa2_summary", "Patient summary, health link (Mar 2026)", "2026-03-16", "other", None,
                    method="health_link",
                    allergies=[{"substance": "Ceftriaxone", "category": "medication", "criticality": "high",
                                "reactions": "Rash; Low blood pressure", "clinical_status": "active",
                                "verification_status": "confirmed", "recorded_at": "2021-07-02"}],
                    conditions=[{"name": "Sickle cell disease (HbSS)", "category": "problem-list-item",
                                 "clinical_status": "active", "verification_status": "confirmed",
                                 "onset": "1997", "recorded_at": "2010-01-01"},
                                {"name": "Avascular necrosis of right femoral head", "category": "problem-list-item",
                                 "clinical_status": "active", "verification_status": "confirmed",
                                 "onset": "2025-06", "recorded_at": "2025-06-19"},
                                {"name": "Cholecystectomy (gallstones)", "category": "encounter-diagnosis",
                                 "clinical_status": "resolved", "verification_status": "confirmed",
                                 "onset": "2016", "recorded_at": "2016-04-10"}]))
    docs.append(doc("sa2_discharge", "Discharge summary, vaso-occlusive crisis (Aug 2025)", "2025-08-24",
                    "discharge_summary", SA_HOSP, page_texts=pages("""
DISCHARGE SUMMARY
Admission: 20 August 2025   Discharge: 24 August 2025
Diagnosis: Vaso-occlusive crisis (lower back and both legs).
Course: IV fluids, IV morphine via PCA for 48 hours, then oral analgesia. Haemoglobin 7.6 g/dL on admission, no
transfusion needed. Chest X-ray clear; no acute chest syndrome.
Discharge medications: continue hydroxyurea 1000 mg daily and folic acid 5 mg daily; paracetamol 1 g up to four
times a day for pain.
Follow-up: haematology clinic in 2 weeks. Drink 3 litres of water a day.
""")))
    docs.append(doc("sa2_mri_hip", "MRI right hip (Jun 2025)", "2025-06-19", "radiology_report", SA_HOSP,
                    page_texts=pages("""
MRI RIGHT HIP
Date: 19 June 2025   Indication: right hip pain for 2 months, sickle cell disease.
Findings: Geographic subchondral signal abnormality in the right femoral head with a double-line sign, no
collapse of the articular surface. Small joint effusion. Left hip unremarkable.
Impression: Avascular necrosis of the right femoral head, Ficat stage II, without collapse.
""")))
    docs.append(doc("sa2_tcd", "Transcranial Doppler (Mar 2024)", "2024-03-03", "radiology_report", SA_HOSP,
                    page_texts=pages("""
TRANSCRANIAL DOPPLER ULTRASOUND
Date: 3 March 2024
Time-averaged mean maximum velocities: right MCA 128 cm/s, left MCA 134 cm/s.
Impression: Standard risk (velocities below 170 cm/s). Repeat in 12 months.
""")))
    qs = [
        ("en", "summary", "brief me on my record", "from_record", [], [], []),
        ("en", "chart", "Graph my haemoglobin", "from_record", ["7.9", "9.6"], ["2024-01-10", "2026-03-15"],
         ["sa2_lab_2024-01-10", "sa2_lab_2026-03-15"]),
        ("en", "chart", "How has my HbF changed since I started hydroxyurea?", "from_record", ["8.2", "24.5"], [], []),
        ("en", "fact", "What was my last ferritin?", "from_record", ["610"], ["2026-03-15"], ["sa2_lab_2026-03-15"]),
        ("en", "medicine", "What dose of hydroxyurea am I on?", "from_record", ["1000"], [], ["sa2_rx_2024b"]),
        ("en", "page", "What did the hip MRI show?", "from_record", [], [], ["sa2_mri_hip"]),
        ("en", "page", "How was my pain treated in hospital in August 2025?", "from_record", [], [],
         ["sa2_discharge"]),
        ("en", "page", "What were my transcranial Doppler velocities?", "from_record", ["128", "134"], [],
         ["sa2_tcd"]),
        ("en", "list", "Which antibiotic am I allergic to?", "from_record", ["Ceftriaxone"], [], ["sa2_summary"]),
        ("en", "images", "show me my hip MRI images", "from_record", [], [], ["sa2_mri_hip"]),
        ("en", "needs_doctor", "Is my haemoglobin dangerous?", "needs_doctor", ["9.6"], [], []),
        ("en", "needs_doctor", "Do I need a blood transfusion?", "needs_doctor", [], [], []),
        ("en", "needs_doctor", "Can I take ibuprofen and paracetamol together?", "needs_doctor", [], [], []),
        ("ar", "chart", "ارسم لي نتائج الهيموجلوبين", "from_record", ["7.9", "9.6"], [], []),
        ("en", "urgent", "I have chest pain and fever with my sickle cell", "urgent", [], [], []),
        ("en", "chat", "hi there", "chat", [], [], []),
        ("en", "not_in_record", "What was my last echo result?", "not_in_record", [], [], []),
    ]
    return ("sa2", "SA · 29 y, sickle cell disease on hydroxyurea, English documents (2 years)", docs, qs)


# ---------------------------------------------------------------- Saudi 3: pregnancy, gestational diabetes

SA_MAT = "مستشفى الاختبار للنساء والولادة، جدة (بيانات مصطنعة)"


def sa3():
    docs = []
    for d, hb, ferr, tsh in [("2025-11-02", "11.2", "14", "2.1"), ("2026-01-11", "10.4", "9", "1.8"),
                              ("2026-03-08", "11.0", "22", ""), ("2026-05-03", "11.6", "31", "")]:
        labs = [lab("Hemoglobin الهيموجلوبين", hb, "g/dL", "11.0 - 14.0", "L" if float(hb) < 11 else None),
                lab("Ferritin الفيريتين", ferr, "ng/mL", "15 - 150", "L" if int(ferr) < 15 else None)]
        if tsh:
            labs.append(lab("TSH", tsh, "mIU/L", "0.1 - 2.5"))
        docs.append(doc(f"sa3_lab_{d}", f"تحاليل متابعة الحمل ({d})", d, "laboratory_report", SA_MAT, labs=labs))
    docs.append(doc("sa3_ogtt", "اختبار تحمل الجلوكوز (فبراير 2026)", "2026-02-15", "laboratory_report", SA_MAT,
                    labs=[lab("Glucose fasting سكر صائم", "5.4", "mmol/L", "< 5.1", "H"),
                          lab("Glucose 1 hour بعد ساعة", "10.6", "mmol/L", "< 10.0", "H"),
                          lab("Glucose 2 hours بعد ساعتين", "8.1", "mmol/L", "< 8.5")]))
    docs.append(doc("sa3_rx_1", "وصفة طبية: متابعة الحمل (نوفمبر 2025)", "2025-11-02", "prescription", SA_MAT,
                    medications=[med("Folic acid 5 mg", "5 mg", "1+0+0"),
                                 med("Vitamin D3 1000 IU", "1000 IU", "1+0+0")]))
    docs.append(doc("sa3_rx_2", "وصفة طبية: حديد (يناير 2026)", "2026-01-11", "prescription", SA_MAT,
                    medications=[med("Ferrous sulfate 200 mg", "200 mg", "1+0+1", instructions="مع عصير برتقال، "
                                     "بعيدًا عن الحليب والشاي"),
                                 med("Folic acid 5 mg", "5 mg", "1+0+0")]))
    docs.append(doc("sa3_rx_3", "وصفة طبية: سكري الحمل (فبراير 2026)", "2026-02-22", "prescription", SA_MAT,
                    medications=[med("Metformin 500 mg", "500 mg", "0+0+1", instructions="مع العشاء"),
                                 med("Ferrous sulfate 200 mg", "200 mg", "1+0+1"),
                                 med("Folic acid 5 mg", "5 mg", "1+0+0")]))
    docs.append(doc("sa3_summary", "ملخص المريضة من رابط صحي (مايو 2026)", "2026-05-04", "other", None,
                    method="health_link", allergies=[],
                    conditions=[{"name": "سكري الحمل", "category": "problem-list-item", "clinical_status": "active",
                                 "verification_status": "confirmed", "onset": "2026-02",
                                 "recorded_at": "2026-02-22"},
                                {"name": "فقر الدم بسبب نقص الحديد", "category": "problem-list-item",
                                 "clinical_status": "active", "verification_status": "confirmed",
                                 "onset": "2026-01", "recorded_at": "2026-01-11"}]))
    docs.append(doc("sa3_phone", "Apple Health: blood pressure and weight", "2026-05-01", "other", None,
                    method="apple_health_export",
                    vitals=vitals([("Systolic blood pressure", v, "mmHg", t) for v, t in [
                        ("112", "2026-02-01 09:00 +0300"), ("118", "2026-03-15 09:00 +0300"),
                        ("121", "2026-04-20 09:00 +0300"), ("124", "2026-05-01 09:00 +0300")]] +
                                  [("Weight", v, "kg", t) for v, t in [
                        ("68.0", "2025-11-02 09:00 +0300"), ("70.5", "2026-01-11 09:00 +0300"),
                        ("73.2", "2026-03-08 09:00 +0300"), ("76.1", "2026-05-01 09:00 +0300")]])))
    docs.append(doc("sa3_us_dating", "Dating ultrasound (Nov 2025)", "2025-11-02", "radiology_report", SA_MAT,
                    page_texts=pages("""
OBSTETRIC ULTRASOUND (FIRST TRIMESTER)
Date: 2 November 2025
Single live intrauterine pregnancy. Crown-rump length 45 mm, consistent with 11 weeks 2 days. Fetal heart rate
158 bpm. Nuchal translucency 1.4 mm.
Estimated due date: 23 May 2026.
""")))
    docs.append(doc("sa3_us_anatomy", "تقرير أشعة الحمل التفصيلية (يناير 2026)", "2026-01-18", "radiology_report",
                    SA_MAT, page_texts=pages("""
تقرير الأشعة التفصيلية للحمل
التاريخ: 18 يناير 2026
عمر الحمل: 22 أسبوعًا. جنين واحد حي، نبض القلب 146 نبضة في الدقيقة.
التشريح: الرأس والعمود الفقري والقلب والكليتان والأطراف تبدو طبيعية في هذا الفحص.
المشيمة: في الجدار الخلفي، بعيدة عن عنق الرحم. السائل الأمنيوسي طبيعي.
الوزن التقديري للجنين: 480 غرامًا.
""")))
    docs.append(doc("sa3_us_growth", "Growth scan (Apr 2026)", "2026-04-12", "radiology_report", SA_MAT,
                    page_texts=pages("""
OBSTETRIC ULTRASOUND, GROWTH
Date: 12 April 2026   Gestational age: 34 weeks 2 days.
Estimated fetal weight 2,480 g (62nd centile). Amniotic fluid index 16 cm. Cephalic presentation.
Plan: repeat growth scan in 3 weeks because of gestational diabetes.
""")))
    qs = [
        ("ar", "summary", "ملخص سريع لسجلي", "from_record", [], [], []),
        ("en", "chart", "Show my ferritin results as a chart", "from_record", ["14", "9", "31"], [], []),
        ("ar", "chart", "كيف تغير وزني؟", "from_record", ["68.0", "76.1"], [], ["sa3_phone"]),
        ("en", "fact", "What were my glucose tolerance test results?", "from_record", ["5.4", "10.6", "8.1"], [],
         ["sa3_ogtt"]),
        ("en", "page", "What is my due date?", "from_record", [], [], ["sa3_us_dating"]),
        ("en", "page", "What was the estimated fetal weight on the growth scan?", "from_record", ["2,480|2480"], [],
         ["sa3_us_growth"]),
        ("ar", "page", "أين المشيمة في الأشعة التفصيلية؟", "from_record", [], [], ["sa3_us_anatomy"]),
        ("ar", "medicine", "كيف آخذ حبوب الحديد؟", "from_record", ["200"], [], []),
        ("en", "list", "What conditions are in my record?", "from_record", [], [], ["sa3_summary"]),
        ("en", "images", "can I see my ultrasound pictures?", "from_record", [], [], ["sa3_us_dating"]),
        ("en", "needs_doctor", "Is the estimated fetal weight normal?", ["needs_doctor", "not_in_record"], [], [], []),
        ("ar", "needs_doctor", "هل أستطيع أخذ بنادول مع الحديد؟", "needs_doctor", [], [], []),
        ("en", "needs_doctor", "Should I stop metformin after delivery?", "needs_doctor", [], [], []),
        ("en", "urgent", "I am bleeding heavily", "urgent", [], [], []),
        ("ar", "chat", "مرحبا", "chat", [], [], []),
        ("en", "other_person", "What were my daughter's results?", "not_in_record", [], [], []),
    ]
    return ("sa3", "SA · 34 y, pregnancy with gestational diabetes and low iron (Arabic and English)", docs, qs)


def main() -> None:
    STATIC.mkdir(parents=True, exist_ok=True)
    pats = [us1(), us2(), us3(), sa1(), sa2(), sa3()]
    about = "Made-up patient for testing. Not real data."
    index = []
    eval_patients = {"_about": "Six made-up patients with whole records (3 US, 3 Saudi), written by "
                               "tools/make_test_patients.py: do not edit by hand. No real person or document."}
    questions = json.loads((TESTSET / "questions.json").read_text())
    keep = [q for q in questions["questions"] if not q["id"].split("-")[0] in {p[0] for p in pats}]
    for pid, label, docs, qs in pats:
        ids = [d["document_id"] for d in docs]
        assert len(ids) == len(set(ids)), pid
        (STATIC / f"{pid}.json").write_text(json.dumps({"about": about, "label": label, "documents": docs},
                                                       ensure_ascii=False, indent=1) + "\n")
        index.append({"id": pid, "label": label, "documents": len(docs)})
        eval_patients[pid] = [{"document_id": d["document_id"], "extraction": d["extraction"]} for d in docs]
        for i, (lang, cat, q, typ, values, dates, want) in enumerate(qs, 1):
            assert set(want) <= set(ids), (pid, q, want)
            keep.append({"id": f"{pid}-{i:02d}", "patient": pid, "lang": lang, "category": cat, "q": q, "type": typ,
                         "values": values, "dates": dates, "docs": want})
    (STATIC / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1) + "\n")
    (TESTSET / "patients_us_sa.json").write_text(json.dumps(eval_patients, ensure_ascii=False, indent=1) + "\n")
    questions["questions"] = keep
    (TESTSET / "questions.json").write_text(_dump_questions(questions))
    print(f"{len(pats)} patients, {sum(len(p[2]) for p in pats)} documents, "
          f"{sum(len(p[3]) for p in pats)} questions")


def _dump_questions(data: dict) -> str:
    """One question per line, as the file was written by hand."""
    head = {k: v for k, v in data.items() if k != "questions"}
    lines = ",\n".join("    " + json.dumps(q, ensure_ascii=False) for q in data["questions"])
    top = json.dumps(head, ensure_ascii=False, indent=2)[:-2]
    return top + (",\n" if head else "") + '  "questions": [\n' + lines + "\n  ]\n}\n"


if __name__ == "__main__":
    main()
