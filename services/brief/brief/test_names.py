"""Plain test names and printed-flag words for the brief's results tables, as the Medora app shows them.

The names are the app's own (`data/glossary.ts` in the Medora app): keep the two lists in step. They say what a
test is called in plain words, never what a result means. The status words come only from the flag the lab
printed (H, HIGH, HH, + and L, LOW, LL, -): the brief does not compare values with ranges, and a flag it cannot
read (A, *, abnormal) is shown as printed, with no word added.
"""

from __future__ import annotations

import re

_I = re.IGNORECASE

NAMES: list[tuple[re.Pattern[str], str, str]] = [
    (re.compile(r"^(haemoglobin|hemoglobin|hgb|hb)$", _I), "Haemoglobin", "الهيموغلوبين"),
    (re.compile(r"a1c|hba1c|glycated", _I), "HbA1c (3-month sugar)", "السكر التراكمي"),
    (re.compile(r"glucose", _I), "Blood sugar", "سكر الدم"),
    (re.compile(r"^hbf|fetal h", _I), "HbF (fetal haemoglobin)", "الهيموغلوبين الجنيني"),
    (re.compile(r"reticulocyte", _I), "Young red cells", "الخلايا الشبكية"),
    (re.compile(r"ferritin", _I), "Ferritin (iron store)", "مخزون الحديد (الفيريتين)"),
    (re.compile(r"^ldh|lactate dehydrogenase", _I), "LDH", "إنزيم LDH"),
    (re.compile(r"bilirubin", _I), "Bilirubin", "البيليروبين"),
    (re.compile(r"^ldl", _I), 'LDL ("bad" cholesterol)', "الكوليسترول الضار"),
    (re.compile(r"^hdl", _I), 'HDL ("good" cholesterol)', "الكوليسترول النافع"),
    (re.compile(r"triglyceride", _I), "Triglycerides", "الدهون الثلاثية"),
    (re.compile(r"^creatinine$", _I), "Creatinine (kidneys)", "الكرياتينين (الكلى)"),
    (re.compile(r"egfr", _I), "eGFR (kidney filtering)", "معدل ترشيح الكلى"),
    (re.compile(r"albumin.*creatinine|acr|microalb", _I), "Urine protein (ACR)", "البروتين في البول"),
    (re.compile(r"potassium", _I), "Potassium", "البوتاسيوم"),
    (re.compile(r"sodium", _I), "Sodium", "الصوديوم"),
    (re.compile(r"^inr|prothrombin", _I), "INR (blood thinning)", "سيولة الدم (INR)"),
    (re.compile(r"bnp", _I), "NT-proBNP (heart strain)", "هرمون إجهاد القلب"),
    (re.compile(r"^wbc|white blood", _I), "White blood cells", "كريات الدم البيضاء"),
    (re.compile(r"^rbc|red blood cell count", _I), "Red blood cells", "كريات الدم الحمراء"),
    (re.compile(r"platelet", _I), "Platelets", "الصفائح الدموية"),
    (re.compile(r"hematocrit|haematocrit|^hct$", _I), "Haematocrit", "الهيماتوكريت"),
    (re.compile(r"^mcv$", _I), "Red cell size (MCV)", "حجم الكرية الحمراء"),
    (re.compile(r"^mchc?$", _I), "Haemoglobin per red cell", "الهيموغلوبين في الكرية"),
    (re.compile(r"rdw", _I), "Red cell size range (RDW)", "تفاوت حجم الكريات"),
    (re.compile(r"neutrophil", _I), "Neutrophils", "العدلات"),
    (re.compile(r"lymphocyte", _I), "Lymphocytes", "الخلايا اللمفاوية"),
    (re.compile(r"^tsh", _I), "TSH (thyroid)", "هرمون الغدة الدرقية"),
    (re.compile(r"vitamin d|25-oh", _I), "Vitamin D", "فيتامين د"),
    (re.compile(r"^alt|alanine", _I), "ALT (liver)", "إنزيم الكبد ALT"),
    (re.compile(r"^ast|aspartate", _I), "AST (liver)", "إنزيم الكبد AST"),
    (re.compile(r"^total cholesterol|^cholesterol", _I), "Total cholesterol", "الكوليسترول الكلي"),
]

STATUS = {"above": ("↑ Above the lab's range", "↑ أعلى من معدل المختبر"),
          "below": ("↓ Below the lab's range", "↓ أقل من معدل المختبر")}


def plain_name(printed: str | None) -> tuple[str, str] | None:
    """(English, Arabic) plain name of a test as printed, or None when the app has none for it."""
    t = (printed or "").strip()
    for pattern, en, ar in NAMES:
        if pattern.search(t):
            return en, ar
    return None


def flag_direction(flag: str | None) -> str | None:
    """'above' or 'below' from the printed flag only; None when the flag says neither."""
    f = (flag or "").strip().upper()
    if re.match(r"^(H|HIGH|HH|\+)", f):
        return "above"
    if re.match(r"^(L|LOW|LL|-)", f):
        return "below"
    return None
