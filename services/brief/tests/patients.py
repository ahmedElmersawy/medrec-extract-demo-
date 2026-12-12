"""15 made-up patients for the visit brief (spec section 6). Every name, value, clinic and lab is invented.

Each patient: Layer 0 documents (run through the real Layer 1 build), what the patient typed, the visits they
picked, options, and the expected brief content written by hand (`expect`).
"""

from __future__ import annotations

from dataclasses import dataclass, field

AS_OF = "2026-12-12"
LAB_A = "Fictional Lab A (synthetic)"
LAB_AR = "مختبر الوهمي (synthetic)"
CLINIC = "Fictional Clinic (synthetic)"


def lab(name, value, unit=None, rng=None, flag=None) -> dict:
    return {"test_name": name, "value": value, "unit": unit, "reference_range": rng, "flag": flag}


def med(name, dosage=None, frequency=None, route=None) -> dict:
    return {"name": name, "dosage": dosage, "frequency": frequency, "route": route}


def vit(name, value, unit, at) -> dict:
    return {"name": name, "value": value, "unit": unit, "measured_at": at}


def doc(doc_id, date, labs=(), meds=(), vitals=(), kind="laboratory_report", org=LAB_A, needs_review=None) -> dict:
    d = {"document_id": doc_id, "extraction": {
        "status": "success", "extraction_method": "pdf_text_llm", "document_type": kind, "organization": org,
        "report_date": date, "labs": list(labs), "medications": list(meds), "vitals": list(vitals)}}
    if needs_review is not None:
        d["needs_review"] = needs_review
    return d


@dataclass
class Patient:
    pid: str
    documents: list[dict]
    patient: dict = field(default_factory=dict)
    visits: list[dict] = field(default_factory=list)
    options: dict = field(default_factory=dict)
    confirm: list[str] = field(default_factory=list)  # medicine names the patient confirms (keys looked up later)
    expect: dict = field(default_factory=dict)


def _many_tests() -> list[dict]:
    return [lab(f"Synthetic test {i:02d}", f"{i}.{i % 10}", "U/L", f"{i - 1}-{i + 5}") for i in range(1, 65)]


PATIENTS: list[Patient] = [
    Patient(
        "p01_en_diabetes",
        [doc("p01-a", "2026-11-20", [lab("HbA1c", "7.1", "%", "4.0-5.6", "H"), lab("Creatinine", "0.9", "mg/dL",
                                                                                     "0.7-1.3")],
             [med("Metformin 500 mg tablet", "500 mg", "twice daily")], [vit("Blood pressure", "132/84", "mmHg",
                                                                             "2026-11-20")]),
         doc("p01-b", "2026-08-14", [lab("HbA1c", "7.9", "%", "4.0-5.6", "H")]),
         doc("p01-c", "2026-02-02", [lab("HbA1c", "8.4", "%", "4.0-5.6", "H")])],
        patient={"reason": "Diabetes follow-up and morning tiredness", "questions": ["Should I repeat HbA1c?"],
                 "allergies": "Penicillin"},
        options={"language": "en"}, confirm=["Metformin 500 mg tablet"],
        expect={"tests": [("Creatinine", "0.9", "2026-11-20", None, None, None, None),  # same date: A to Z
                          ("HbA1c", "7.1", "2026-11-20", "7.9", "2026-08-14", "-0.8", 98)],
                "confirmed": ["Metformin 500 mg tablet"], "unconfirmed": [], "vitals": [("Blood pressure", "132/84")],
                "checks": [], "translations": 0}),
    Patient(
        "p02_ar_lab",
        [doc("p02-a", "2026-10-05", [lab("الهيموجلوبين السكري", "6.4", "%", "4.0-5.6", "مرتفع"),
                                     lab("الكوليسترول الكلي", "212", "mg/dL", "< 200")], org=LAB_AR),
         doc("p02-b", "2026-04-01", [lab("السكر التراكمي", "6.9", "%", "4.0-5.6", "مرتفع")], org=LAB_AR)],
        patient={"reason": "مراجعة نتائج التحاليل", "symptoms": "عطش وكثرة التبول"},
        options={"language": "ar"},
        expect={"tests": [("HbA1c", "6.4", "2026-10-05", "6.9", "2026-04-01", "-0.5", 187),
                          ("Total cholesterol", "212", "2026-10-05", None, None, None, None)],
                "confirmed": [], "unconfirmed": [], "vitals": [], "checks": [], "translations": 0}),
    Patient(
        "p03_mixed_both",
        [doc("p03-a", "2026-09-10", [lab("Hemoglobin", "12.1", "g/dL", "12-16", "L"),
                                     lab("الهيموجلوبين السكري", "5.9", "%", "4.0-5.6", "H")],
             [med("Ferrous sulfate", "325 mg", "once daily")], org=LAB_AR),
         doc("p03-b", "2026-06-10", [lab("HbA1c", "6.1", "%", "4.0-5.6", "H"), lab("Hemoglobin", "11.4", "g/dL",
                                                                                   "12-16", "L")])],
        patient={"reason": "أشعر بالدوخة عند الوقوف", "questions": ["Is my iron dose right?"]},
        options={"language": "both"},
        expect={"tests": [("HbA1c", "5.9", "2026-09-10", "6.1", "2026-06-10", "-0.2", 92),
                          ("Hemoglobin", "12.1", "2026-09-10", "11.4", "2026-06-10", "+0.7", 92)],
                "confirmed": [], "unconfirmed": ["Ferrous sulfate"], "vitals": [],
                "checks": ["unconfirmed_medicines"], "translations": 2}),
    Patient(
        "p04_conflict",
        [doc("p04-a", "2026-05-03", [lab("HbA1c", "6.8", "%", "4.0-5.6", "H")]),
         doc("p04-b", "2026-05-03", [lab("HbA1c", "7.4", "%", "4.0-5.6", "H")], org="Fictional Lab B (synthetic)")],
        options={"language": "en"},
        expect={"tests_names": ["HbA1c"], "checks": ["conflicting_values"], "confirmed": [], "unconfirmed": [],
                "vitals": []}),
    Patient(
        "p05_undated",
        [doc("p05-a", None, [lab("TSH", "2.1", "mIU/L", "0.4-4.0"), lab("Free T4", "1.2", "ng/dL", "0.8-1.8")]),
         doc("p05-b", "2026-07-01", [lab("TSH", "3.4", "mIU/L", "0.4-4.0")])],
        patient={"reason": "Thyroid check"}, options={"language": "en"},
        expect={"tests_names": ["TSH"], "checks": ["undated_results"], "confirmed": [], "unconfirmed": [],
                "vitals": []}),
    Patient(
        "p06_units",
        [doc("p06-a", "2026-10-01", [lab("Glucose fasting", "104", "mg/dL", "70-99", "H")]),
         doc("p06-b", "2026-09-01", [lab("Glucose fasting", "5.6", "mmol/L", "3.9-5.5", "H")])],
        options={"language": "en"},
        expect={"tests_count": 2, "checks": ["same_test_in_different_units"], "confirmed": [], "unconfirmed": [],
                "vitals": []}),
    Patient(
        "p07_duplicate",
        [doc("p07-a", "2026-08-20", [lab("ALT", "41", "U/L", "7-56")]),
         doc("p07-b", "2026-08-20", [lab("ALT", "41", "U/L", "7-56")])],
        options={"language": "en"},
        expect={"tests_names": ["ALT"], "checks": ["duplicate_documents"], "confirmed": [], "unconfirmed": [],
                "vitals": [], "duplicate_of": {"2": 1}}),
    Patient(
        "p08_many_tests",
        [doc("p08-a", "2026-11-01", _many_tests())],
        options={"language": "both"},
        expect={"tests_count": 10, "more_tests": 54, "confirmed": [], "unconfirmed": [], "vitals": [], "checks": []}),
    Patient(
        "p09_meds_only",
        [doc("p09-a", "2026-11-11", meds=[med("Amlodipine 5 mg", "5 mg", "once daily"),
                                          med("Atorvastatin 20 mg", "20 mg", "at night")],
             kind="prescription", org=CLINIC)],
        patient={"reason": "Blood pressure review"}, options={"language": "en"}, confirm=["Amlodipine 5 mg"],
        expect={"tests_count": 0, "confirmed": ["Amlodipine 5 mg"], "unconfirmed": ["Atorvastatin 20 mg"],
                "vitals": [], "checks": ["unconfirmed_medicines"]}),
    Patient("p10_empty", [doc("p10-a", "2026-11-01")], options={"language": "en"}, expect={"error": "nothing_to_show"}),
    Patient(
        "p11_vitals",
        [doc("p11-a", "2026-11-30", vitals=[vit("Blood pressure", "128/82", "mmHg", "2026-11-30"),
                                            vit("Heart rate", "76", "bpm", "2026-11-30"),
                                            vit("Weight", "81.5", "kg", "2026-11-30"),
                                            vit("Temperature", "36.8", "°C", "2026-11-30"),
                                            vit("SpO2", "98", "%", "2026-11-30")], kind="discharge_summary",
             org=CLINIC),
         doc("p11-b", "2026-10-15", vitals=[vit("Weight", "83.0", "kg", "2026-10-15")], kind="other", org=CLINIC)],
        options={"language": "ar"},
        expect={"tests_count": 0, "vitals_count": 4, "vital_prev": {"Weight": ("81.5", "83.0")},
                "vital_names": ["Blood pressure", "Heart rate", "Weight", "Temperature"], "confirmed": [],
                "unconfirmed": [], "checks": []}),
    Patient(
        "p12_pinned_hidden",
        [doc("p12-a", "2026-11-01", [lab("ALT", "30", "U/L", "7-56"), lab("AST", "28", "U/L", "8-48")]),
         doc("p12-b", "2024-03-01", [lab("Vitamin D", "18", "ng/mL", "30-100", "L")])],
        options={"language": "en"},
        expect={"pin": "25-OH Vitamin D", "hide": "AST", "tests_names": ["25-OH Vitamin D", "ALT"], "confirmed": [],
                "unconfirmed": [], "vitals": [], "checks": []}),
    Patient(
        "p13_visits",
        [doc("p13-a", "2026-11-01", [lab("LDL cholesterol", "142", "mg/dL", "< 100", "H")])],
        visits=[{"date": d, "clinic": CLINIC, "visit_title": f"Visit {d}", "preliminary_assessment": "As said by "
                 "the doctor (synthetic)", "medications": [{"name": "Rosuvastatin", "dosage": "10 mg",
                                                             "context": "prescribed"}],
                 "ordered_tests": [{"name": "Lipid profile"}]}
                for d in ("2026-01-10", "2026-04-10", "2026-07-10", "2026-10-10")],
        options={"language": "en"},
        expect={"visits": ["2026-10-10", "2026-07-10", "2026-04-10"], "confirmed": [], "unconfirmed": [],
                "vitals": [], "checks": []}),
    Patient(
        "p14_old_results",
        [doc("p14-a", "2024-06-01", [lab("Ferritin", "22", "ng/mL", "30-400", "L")])],
        patient={"reason": "First visit with a new doctor"}, options={"language": "en"},
        expect={"tests_count": 0, "appendix_tests": 1, "confirmed": [], "unconfirmed": [], "vitals": [],
                "checks": []}),
    Patient(
        "p15_long_text",
        [doc("p15-a", "2026-12-01", [lab(f"اختبار {i}", str(i), "mg/dL", "1-9") for i in range(1, 13)],
             [med(f"Medicine {c}", "1 tablet", "daily") for c in "ABCDEFG"], org=LAB_AR, needs_review=True)],
        patient={"reason": "أعاني من صداع متكرر منذ ثلاثة أسابيع، يزداد في المساء، مع غثيان خفيف أحيانًا. " * 5,
                 "symptoms": "صداع، غثيان، تعب، صعوبة في النوم، " * 8,
                 "questions": ["سؤال طويل عن الأدوية الحالية وكيفية تناولها مع الطعام وفي أي وقت من اليوم؟ " * 2] * 5,
                 "allergies": "لا شيء معروف", "conditions": "ارتفاع ضغط الدم", "name": "Synthetic Patient",
                 "age": "54"},
        options={"language": "both", "show_identity": True},
        expect={"identity": True, "fits": True, "checks": ["source_needs_review", "unconfirmed_medicines"]}),
]
