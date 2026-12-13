"""Synthetic report specifications: panels, fictional people/labs, value generation, truth rows.

Everything here is FICTIONAL. Lab names carry "(fictional)" / "تجريبي"; MRNs start with "SYN-".
Truth values are computed here from known numbers, independently of medrec's parser.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Literal

AR_DIGITS = str.maketrans("0123456789.", "٠١٢٣٤٥٦٧٨٩٫")


@dataclass(frozen=True)
class TestTpl:
    canonical: str
    en: str
    ar: str
    unit: str
    kind: Literal["between", "lt", "gt"]
    low: float | None
    high: float | None
    dec: int  # value decimals
    rdec: int | None = None  # range decimals (default = dec)


def T(c, en, ar, unit, kind, lo, hi, dec, rdec=None) -> TestTpl:
    return TestTpl(c, en, ar, unit, kind, lo, hi, dec, rdec)


PANELS: dict[str, list[TestTpl]] = {
    "cbc": [
        T("wbc", "WBC", "كريات الدم البيضاء", "x10³/µL", "between", 4.0, 11.0, 1),
        T("rbc", "RBC", "كريات الدم الحمراء", "x10⁶/µL", "between", 4.5, 5.9, 2),
        T("hemoglobin", "Hemoglobin", "الهيموجلوبين", "g/dL", "between", 13.0, 17.0, 1),
        T("hematocrit", "Hematocrit", "الهيماتوكريت", "%", "between", 40.0, 52.0, 1),
        T("mcv", "MCV", "متوسط حجم الكرية", "fL", "between", 80.0, 100.0, 1),
        T("mch", "MCH", "متوسط هيموجلوبين الكرية", "pg", "between", 27.0, 33.0, 1),
        T("mchc", "MCHC", "متوسط تركيز هيموجلوبين الكرية", "g/dL", "between", 32.0, 36.0, 1),
        T("rdw", "RDW-CV", "عرض توزيع كريات الدم الحمراء", "%", "between", 11.5, 14.5, 1),
        T("platelets", "Platelet Count", "الصفائح الدموية", "x10³/µL", "between", 150, 400, 0),
        T("neutrophils_pct", "Neutrophils %", "العدلات %", "%", "between", 40.0, 75.0, 1),
        T("lymphocytes_pct", "Lymphocytes %", "الخلايا اللمفاوية %", "%", "between", 20.0, 45.0, 1),
    ],
    "lipid": [
        T("cholesterol_total", "Total Cholesterol", "الكوليسترول الكلي", "mg/dL", "lt", None, 200, 0),
        T("ldl", "LDL Cholesterol", "الكوليسترول الضار", "mg/dL", "lt", None, 130, 0),
        T("hdl", "HDL Cholesterol", "الكوليسترول النافع", "mg/dL", "gt", 40, None, 0),
        T("triglycerides", "Triglycerides", "الدهون الثلاثية", "mg/dL", "lt", None, 150, 0),
    ],
    "lipid_mmol": [
        T("cholesterol_total", "Total Cholesterol", "الكوليسترول الكلي", "mmol/L", "lt", None, 5.2, 2, 1),
        T("ldl", "LDL Cholesterol", "الكوليسترول الضار", "mmol/L", "lt", None, 3.4, 2, 1),
        T("hdl", "HDL Cholesterol", "الكوليسترول النافع", "mmol/L", "gt", 1.0, None, 2, 1),
        T("triglycerides", "Triglycerides", "الدهون الثلاثية", "mmol/L", "lt", None, 1.7, 2, 1),
    ],
    "glucose": [
        T("glucose_fasting", "Fasting Blood Glucose", "سكر الدم الصائم", "mg/dL", "between", 70, 100, 0),
        T("hba1c", "HbA1c", "السكر التراكمي", "%", "between", 4.0, 5.6, 1),
    ],
    "glucose_mmol": [
        T("glucose_fasting", "Fasting Blood Glucose", "سكر الدم الصائم", "mmol/L", "between", 3.9, 5.6, 1),
    ],
    "thyroid": [
        T("tsh", "TSH", "الهرمون المنبه للغدة الدرقية", "µIU/mL", "between", 0.40, 4.00, 2),
        T("ft4", "Free T4", "الثيروكسين الحر", "ng/dL", "between", 0.80, 1.80, 2),
        T("ft3", "Free T3", "ثلاثي يود الثيرونين الحر", "pg/mL", "between", 2.3, 4.2, 1),
    ],
    "vitamins": [
        T("vitamin_d_25oh", "25-OH Vitamin D", "فيتامين د", "ng/mL", "between", 30, 100, 1, 0),
        T("vitamin_b12", "Vitamin B12", "فيتامين ب12", "pg/mL", "between", 200, 900, 0),
        T("ferritin", "Ferritin", "الفيريتين", "ng/mL", "between", 30, 400, 0),
    ],
    "renal": [
        T("creatinine", "Creatinine", "الكرياتينين", "mg/dL", "between", 0.70, 1.30, 2),
        T("urea", "Blood Urea Nitrogen", "اليوريا", "mg/dL", "between", 7, 20, 0),
        T("sodium", "Sodium", "الصوديوم", "mmol/L", "between", 135, 145, 0),
        T("potassium", "Potassium", "البوتاسيوم", "mmol/L", "between", 3.5, 5.1, 1),
    ],
    "liver": [
        T("alt", "ALT (SGPT)", "ناقلة أمين الألانين", "U/L", "between", 7, 56, 0),
        T("ast", "AST (SGOT)", "ناقلة أمين الأسبارتات", "U/L", "between", 10, 40, 0),
        T("alp", "Alkaline Phosphatase", "الفوسفاتاز القلوي", "U/L", "between", 44, 147, 0),
        T("bilirubin_total", "Total Bilirubin", "البيليروبين الكلي", "mg/dL", "between", 0.1, 1.2, 1),
        T("albumin", "Albumin", "الألبومين", "g/dL", "between", 3.5, 5.0, 1),
    ],
    "crp": [T("crp", "C-Reactive Protein", "البروتين التفاعلي سي", "mg/L", "lt", None, 5.0, 1)],
}
PANEL_TITLES = {
    "cbc": ("Complete Blood Count (CBC)", "تعداد الدم الكامل"),
    "lipid": ("Lipid Profile", "دهون الدم"), "lipid_mmol": ("Lipid Profile", "دهون الدم"),
    "glucose": ("Diabetes Panel", "سكر الدم"), "glucose_mmol": ("Glucose", "سكر الدم"),
    "thyroid": ("Thyroid Function", "وظائف الغدة الدرقية"),
    "vitamins": ("Vitamins & Iron Stores", "الفيتامينات ومخزون الحديد"),
    "renal": ("Renal Function & Electrolytes", "وظائف الكلى والأملاح"),
    "liver": ("Liver Function", "وظائف الكبد"), "crp": ("Inflammation", "مؤشرات الالتهاب"),
}

# ---------------------------------------------------------------- fictional entities

FIRST_EN = ["Omar", "Layla", "Khalid", "Noura", "Faisal", "Reem", "Yousef", "Huda", "Tariq", "Dana", "Sami", "Lina"]
FIRST_AR = ["عمر", "ليلى", "خالد", "نورة", "فيصل", "ريم", "يوسف", "هدى", "طارق", "دانة", "سامي", "لينا"]
LAST_EN = ["Al-Fictional", "Al-Sampleh", "Al-Testani", "Al-Demoudi", "Al-Mockari", "Al-Synthi"]
LAST_AR = ["الافتراضي", "النموذجي", "التجريبي", "العيني", "الاختباري", "المحاكي"]
LABS = [
    ("Demo Valley Medical Laboratory (fictional)", "مختبر الوادي النموذجي (تجريبي)"),
    ("Sample Crescent Diagnostics (fictional)", "مركز الهلال التجريبي للتشخيص"),
    ("Test Oasis Clinical Lab (fictional)", "مختبر الواحة التجريبي"),
    ("Mock Palm Hospital Laboratory (fictional)", "مختبر مستشفى النخلة الافتراضي"),
]
DOCTORS = ["Dr. A. Placeholder", "Dr. S. Example", "Dr. M. Fictive", "Dr. R. Specimen"]


# ---------------------------------------------------------------- truth rows


@dataclass
class Row:
    tid: str
    canonical: str
    name: str  # as printed
    value_raw: str
    value_numeric: float
    qualifier: str | None
    unit: str | None
    range_raw: str | None
    low: float | None
    high: float | None
    flag_printed: str | None
    flag_computed: str
    page: int = 0
    bbox: list[float] | None = None

    def truth(self) -> dict:
        return {
            "tid": self.tid, "test_name_raw": self.name, "test_name_canonical": self.canonical,
            "value_raw": self.value_raw, "value_numeric": self.value_numeric, "value_qualifier": self.qualifier,
            "unit_raw": self.unit, "ref_range_raw": self.range_raw, "ref_low": self.low, "ref_high": self.high,
            "flag_printed": self.flag_printed, "flag_computed": self.flag_computed, "page": self.page,
            "bbox": self.bbox,
        }


def truth_flag(v: float, q: str | None, t: TestTpl) -> str:
    """Independent re-implementation of the range semantics (a-b inclusive, <b and >a exclusive)."""
    if q == "<":  # interval [0, v)
        if t.kind == "lt":
            return "normal" if v <= t.high else "unknown"
        if t.kind == "between":
            return "low" if v <= t.low else ("normal" if t.low <= 0 and v <= t.high else "unknown")
        return "low" if v <= t.low else "unknown"
    if t.kind == "between":
        return "low" if v < t.low else "high" if v > t.high else "normal"
    if t.kind == "lt":
        return "high" if v >= t.high else "normal"
    return "low" if v <= t.low else "normal"


@dataclass
class Style:
    name: Literal["a", "b", "c"]
    print_flags: bool
    flag_symbols: tuple[str, str] = ("L", "H")  # (low, high); style c prints "*" for both
    range_sep: str = " - "
    decimal_comma: bool = False
    arabic_digit_prob: float = 0.0
    arabic_name_prob: float = 0.0


def fmt(x: float, d: int, style: Style) -> str:
    s = f"{x:.{d}f}"
    return s.replace(".", ",") if style.decimal_comma else s


def to_ar(s: str) -> str:
    return s.translate(AR_DIGITS)


def make_range(t: TestTpl, style: Style, rng: random.Random) -> str:
    d = t.dec if t.rdec is None else t.rdec
    if t.kind == "between":
        s = f"{fmt(t.low, d, style)}{style.range_sep}{fmt(t.high, d, style)}"
    elif t.kind == "lt":
        s = f"< {fmt(t.high, d, style)}"
    else:
        s = f"> {fmt(t.low, d, style)}"
    return to_ar(s) if rng.random() < style.arabic_digit_prob else s


def draw_value(t: TestTpl, rng: random.Random, abnormal: bool) -> float:
    if t.kind == "between":
        w = t.high - t.low
        if not abnormal:
            v = rng.uniform(t.low + 0.1 * w, t.high - 0.1 * w)
        elif rng.random() < 0.5 and t.low > 0:
            v = rng.uniform(max(t.low * 0.5, t.low - 0.4 * w), t.low - 0.05 * w)
        else:
            v = rng.uniform(t.high + 0.05 * w, t.high + 0.5 * w)
    elif t.kind == "lt":
        v = rng.uniform(0.5 * t.high, 0.95 * t.high) if not abnormal else rng.uniform(1.05 * t.high, 1.6 * t.high)
    else:
        v = rng.uniform(1.05 * t.low, 2.0 * t.low) if not abnormal else rng.uniform(0.5 * t.low, 0.95 * t.low)
    return max(v, 10 ** -t.dec)


def make_row(
    tid: str, t: TestTpl, style: Style, rng: random.Random, *, abnormal_prob: float = 0.25,
    force_value: str | None = None, lang: str = "en", with_range: bool = True,
) -> Row:
    qualifier = None
    if force_value is not None:
        raw_ascii = force_value
        if raw_ascii.startswith("<"):
            qualifier, v = "<", float(raw_ascii[1:])
        else:
            v = float(raw_ascii)
    else:
        v = round(draw_value(t, rng, rng.random() < abnormal_prob), t.dec)
        raw_ascii = f"{v:.{t.dec}f}"
    value_raw = raw_ascii.replace(".", ",") if style.decimal_comma else raw_ascii
    if rng.random() < style.arabic_digit_prob:
        value_raw = to_ar(value_raw)
    flag = truth_flag(v, qualifier, t) if with_range else "unknown"
    printed = None
    if style.print_flags and flag in ("low", "high"):
        printed = style.flag_symbols[0] if flag == "low" else style.flag_symbols[1]
    name = t.ar if (lang == "ar_en" and rng.random() < style.arabic_name_prob) else t.en
    return Row(
        tid=tid, canonical=t.canonical, name=name, value_raw=value_raw, value_numeric=v, qualifier=qualifier,
        unit=t.unit, range_raw=make_range(t, style, rng) if with_range else None,
        low=t.low if with_range else None, high=t.high if with_range else None,
        flag_printed=printed, flag_computed=flag,
    )


# ---------------------------------------------------------------- report structure


@dataclass
class Section:
    title_en: str
    title_ar: str
    rows: list[Row]
    continued: bool = False


@dataclass
class Page:
    kind: Literal["table", "narrative", "blank"]
    sections: list[Section] = field(default_factory=list)
    paragraphs: list[list[str | Row]] = field(default_factory=list)  # narrative pieces
    narrative_title: str = ""


@dataclass
class Report:
    doc_id: str
    doc_type: str
    medium: Literal["digital", "scanned", "photo"]
    lang: Literal["en", "ar_en"]
    style: Style
    lab_en: str
    lab_ar: str
    patient_en: str
    patient_ar: str
    mrn: str
    doctor: str
    collection: date
    report: date
    date_fmt: str
    pages: list[Page]
    traps: list[str] = field(default_factory=list)
    photo_quality: Literal["ok", "poor"] = "ok"
    hijri_line: str | None = None

    def rows(self) -> list[Row]:
        out: list[Row] = []
        for i, p in enumerate(self.pages, start=1):
            for s in p.sections:
                for r in s.rows:
                    r.page = i
                    out.append(r)
            for para in p.paragraphs:
                for piece in para:
                    if isinstance(piece, Row):
                        piece.page = i
                        out.append(piece)
        return out

    def date_str(self, d: date) -> str:
        s = d.strftime(self.date_fmt)
        return to_ar(s) if self.lang == "ar_en" and self.style.arabic_digit_prob > 0.3 else s


def random_dates(rng: random.Random) -> tuple[date, date]:
    c = date(2026, 1, 5) + timedelta(days=rng.randint(0, 300))
    return c, c + timedelta(days=rng.choice([0, 0, 1, 1, 2, 3]))


def random_people(rng: random.Random) -> dict:
    i, j = rng.randrange(len(FIRST_EN)), rng.randrange(len(LAST_EN))
    lab = rng.choice(LABS)
    return {
        "patient_en": f"{FIRST_EN[i]} {LAST_EN[j]}", "patient_ar": f"{FIRST_AR[i]} {LAST_AR[j]}",
        "mrn": f"SYN-{rng.randint(100000, 999999)}", "lab_en": lab[0], "lab_ar": lab[1], "doctor": rng.choice(DOCTORS),
    }
