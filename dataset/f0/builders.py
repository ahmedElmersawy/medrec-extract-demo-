"""Feature 0 synthetic document builders. Each returns an FDoc: page blocks to render + the truth,
built from the known values (never parsed back from the rendering). All entities are fictional."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import date, timedelta

from hijridate import Gregorian

from dataset.f0 import vocab as V
from dataset.spec import PANEL_TITLES, PANELS, Style, make_row, random_people, to_ar

AR_DIGITS = str.maketrans("0123456789.", "٠١٢٣٤٥٦٧٨٩٫")


@dataclass
class Block:
    kind: str  # heading | para | table | meds
    text: str = ""
    header: list[str] = field(default_factory=list)
    rows: list[list[str | None]] = field(default_factory=list)
    classes: list[str] = field(default_factory=list)
    ltr: list[bool] = field(default_factory=list)
    lines: list[str] = field(default_factory=list)
    continued: bool = False


@dataclass
class FPage:
    blocks: list[Block] = field(default_factory=list)
    blank: bool = False


@dataclass
class FDoc:
    doc_id: str
    kind: str
    document_type: str
    language: str  # ar | en | mixed
    rtl: bool
    org_en: str
    org_ar: str | None
    title: str
    meta: list[tuple[str, str]]
    pages: list[FPage]
    doctor: str
    logo: str = "MED"
    stamp: str | None = None
    hand: bool = False
    hand_meta: bool = False
    repeat_meta: bool = False
    continued_label: str = "continued"
    labs: list[dict] = field(default_factory=list)
    meds: list[dict] = field(default_factory=list)
    report_date_original: str | None = None
    report_date_iso: str | None = None  # the actual date
    report_date_expected: str | None = None  # what the service should return (D41), set independently
    hijri: bool = False
    handwritten: bool = False
    traps: list[str] = field(default_factory=list)

    @property
    def organization(self) -> str:
        return f"{self.org_ar} / {self.org_en}" if self.org_ar else self.org_en


# ------------------------------------------------------------------------------------------ dates

def _date(rng: random.Random) -> date:
    return date(2026, 1, 5) + timedelta(days=rng.randint(0, 300))


def date_text(d: date, rng: random.Random, *, arabic_digits: bool, allow_hijri: bool) -> tuple[str, str | None, bool]:
    """Printed report date + the ISO date the service should return (D41) + hijri flag.
    The expected value is decided here from the chosen FORMAT, independently of the service's parser."""
    choice = rng.choice(["ymd", "dmy", "monthname", "hijri", "both"] if allow_hijri else ["ymd", "dmy", "monthname"])
    if choice in ("hijri", "both"):
        h = Gregorian(d.year, d.month, d.day).to_hijri()
        hs = to_ar(f"{h.year}/{h.month:02d}/{h.day:02d}") + " هـ"
        if choice == "hijri":
            return hs, None, True
        g = d.strftime("%Y-%m-%d")
        return f"{to_ar(g) if arabic_digits else g} م ({hs})", d.isoformat(), True
    if choice == "ymd":
        s, exp = d.strftime("%Y-%m-%d"), d.isoformat()
    elif choice == "dmy":
        s = d.strftime("%d/%m/%Y")
        exp = d.isoformat() if d.day > 12 else None  # dd/mm with both parts <= 12 is ambiguous -> null
    else:
        s, exp = f"{d.day} {d.strftime('%B')} {d.year}", d.isoformat()
    return (to_ar(s) if arabic_digits and choice != "monthname" else s), exp, False


# ------------------------------------------------------------------------------------------ labs

PAGE_UNITS = 13.0  # ~ rows that fit under the header block of an A4 page (Arabic rows are tall)
PANEL_COST = 1.7
AR_HEADER = ["الفحص", "النتيجة", "العلامة", "الوحدة", "المعدل المرجعي"]
EN_HEADER = ["Test", "Result", "Flag", "Unit", "Reference range"]


def lab_rows(panels: list[str], style: Style, rng: random.Random, *, lang: str, start: int = 0) -> list:
    rows = []
    n = start
    for p in panels:
        for t in PANELS[p]:
            n += 1
            rows.append((p, make_row(f"r{n}", t, style, rng, lang="ar_en" if lang != "en" else "en")))
    return rows


def lab_table(rows: list, *, arabic: bool, continued: bool = False) -> Block:
    header = AR_HEADER if arabic else EN_HEADER
    return Block("table", header=header, continued=continued,
                 rows=[[r.name, r.value_raw, r.flag_printed or "", r.unit, r.range_raw] for _, r in rows],
                 classes=["", "val", "flag", "", ""], ltr=[False, True, True, True, True])


def lab_truth(row, page: int) -> dict:
    t = row.truth()
    t["page"] = page
    t.pop("bbox", None)
    return t


def build_lab(doc_id: str, rng: random.Random, *, arabic_body: bool, pages: int = 1, panels: list[str] | None = None,
              allow_hijri: bool = True) -> FDoc:
    people = random_people(rng)
    lang = "ar" if arabic_body and rng.random() < 0.5 else ("mixed" if arabic_body else "en")
    style = Style("a", print_flags=rng.random() < 0.7, arabic_digit_prob=0.6 if arabic_body else 0.0,
                  arabic_name_prob=1.0 if arabic_body else 0.0)
    if panels is None:
        pool = ["cbc", "lipid", "glucose", "renal", "liver", "thyroid", "vitamins", "crp", "lipid_mmol", "glucose_mmol"]
        panels = rng.sample(pool, k=min(len(pool), 2 + 2 * pages))
    rows = lab_rows(panels, style, rng, lang="ar_en" if arabic_body else "en")
    d = _date(rng)
    printed, expected, hijri = date_text(d, rng, arabic_digits=arabic_body and rng.random() < 0.6,
                                         allow_hijri=allow_hijri and arabic_body)
    # Greedy pagination by a height budget (row = 1 unit, panel heading + table header = PANEL_COST units),
    # spread over the requested page count; render_checked() in produce.py still verifies nothing overflows.
    total = len(rows) + PANEL_COST * len(panels)
    cap = min(PAGE_UNITS, max(4.0, total / pages + PANEL_COST))
    chunks: list[list] = [[]]
    used, cur_panel = 0.0, None
    for item in rows:
        cost = 1 + (PANEL_COST if item[0] != cur_panel else 0)
        if chunks[-1] and used + cost > cap:
            chunks.append([])
            used, cur_panel = 0.0, None
            cost = 1 + PANEL_COST
        chunks[-1].append(item)
        used += cost
        cur_panel = item[0]
    fpages, labs = [], []
    for i, chunk in enumerate(chunks):
        blocks = []
        for pname in dict.fromkeys(p for p, _ in chunk):
            en, ar = PANEL_TITLES[pname]
            blocks.append(Block("heading", text=ar if arabic_body else en))
            sec = [x for x in chunk if x[0] == pname]
            prev_panel = chunks[i - 1][-1][0] if i > 0 else None
            blocks.append(lab_table(sec, arabic=arabic_body, continued=(pname == chunk[0][0] == prev_panel)))
        fpages.append(FPage(blocks))
        labs += [lab_truth(r, i + 1) for _, r in chunk]
    lab_ar = people["lab_ar"] if arabic_body else None
    meta = ([("اسم المريض / Patient", people["patient_ar"] if arabic_body else people["patient_en"]),
             ("رقم الملف / MRN", people["mrn"]), ("تاريخ التقرير / Report date", printed),
             ("الطبيب / Doctor", people["doctor"])] if arabic_body else
            [("Patient", people["patient_en"]), ("MRN", people["mrn"]), ("Report date", printed),
             ("Referring doctor", people["doctor"])])
    return FDoc(doc_id=doc_id, kind="lab", document_type="laboratory_report", language=lang, rtl=arabic_body,
                org_en=people["lab_en"], org_ar=lab_ar, title="تقرير المختبر / LABORATORY REPORT" if arabic_body
                else "LABORATORY REPORT", meta=meta, pages=fpages, doctor=people["doctor"], logo="LAB",
                stamp="مختبر تجريبي" if rng.random() < 0.4 else None, repeat_meta=rng.random() < 0.5,
                continued_label="تابع" if arabic_body else "continued", labs=labs, report_date_original=printed,
                report_date_iso=d.isoformat(), report_date_expected=expected, hijri=hijri,
                traps=["arabic_body"] if arabic_body else [])


# ------------------------------------------------------------------------------------------ prescriptions

def _med_line(rng: random.Random, arabic: bool, patterns: set[str], page: int) -> tuple[str, dict]:
    name, strength, _form, route_en, route_ar, kind = rng.choice(V.DRUGS)
    freq = rng.choice(V.FREQUENCIES)
    if kind == "inhaler":
        freq = rng.choice(["2 puffs BID", "2 puffs PRN", "بخّتان مرتين يوميا"])
    if kind == "drops":
        freq = rng.choice(["1 drop TID", "2 drops BID", "قطرة ٣ مرات يوميا"])
    if kind == "injection":
        freq = rng.choice(["OD", "once daily", "at bedtime", "مرة يوميا"])  # frequency only, no dose inside
    duration = rng.choice(V.DURATIONS)
    instr = rng.choice(V.INSTRUCTIONS)
    if "abbreviation" in patterns:
        freq = V.ABBREVIATIONS.get(freq, freq)
    dosage = None if strength == "—" else strength
    route = (route_ar if arabic and rng.random() < 0.5 else route_en) if (kind != "tab" or rng.random() < 0.5) else None
    if "missing_dose" in patterns:
        dosage = None
    if "missing_frequency" in patterns:
        freq = None
    if "missing_duration" in patterns:
        duration = None
    parts = [f"{name} {dosage}" if dosage else name]
    parts += [p for p in (route, freq, duration, instr) if p]
    return " — ".join(parts), {"name": name, "dosage": dosage, "route": route, "frequency": freq, "duration": duration,
                                    "instructions": instr, "page": page}


def build_rx(doc_id: str, rng: random.Random) -> FDoc:
    people = random_people(rng)
    hosp = rng.choice(V.HOSPITALS)
    arabic = rng.random() < 0.6
    n = rng.randint(1, 4)
    lines, meds = [], []
    traps: list[str] = []
    for _ in range(n):
        patterns = {p for p in V.ALQASSIM_PATTERNS[:4] if rng.random() < 0.15}
        traps += sorted(patterns)
        line, med = _med_line(rng, arabic, patterns, 1)
        lines.append(f"{len(lines) + 1}) {line}")
        meds.append(med)
    d = _date(rng)
    printed, expected, hijri = date_text(d, rng, arabic_digits=arabic and rng.random() < 0.5, allow_hijri=arabic)
    hand = rng.random() < 0.75
    meta = [("المريض / Patient", people["patient_ar"] if arabic else people["patient_en"]),
            ("رقم الملف / MRN", people["mrn"]), ("التاريخ / Date", printed),
            ("العيادة / Clinic", rng.choice(V.CLINICS))]
    return FDoc(doc_id=doc_id, kind="rx", document_type="prescription", language="mixed" if arabic else "en",
                rtl=False, org_en=hosp[0], org_ar=hosp[1], title="وصفة طبية / PRESCRIPTION", meta=meta,
                pages=[FPage([Block("meds", lines=lines)])], doctor=people["doctor"], logo="Rx", hand=hand,
                hand_meta=hand and rng.random() < 0.5, meds=meds, report_date_original=printed,
                report_date_iso=d.isoformat(), report_date_expected=expected, hijri=hijri, handwritten=hand,
                traps=sorted(set(traps)) + (["handwriting"] if hand else []))


# ------------------------------------------------------------------------------------------ other types

def build_sick_leave(doc_id: str, rng: random.Random) -> FDoc:
    """Filled Saudi sick-leave medical report (fields as on the civil-service form, fake data)."""
    people = random_people(rng)
    hosp = rng.choice(V.HOSPITALS)
    d = _date(rng)
    h = Gregorian(d.year, d.month, d.day).to_hijri()
    issue = to_ar(f"{h.year}/{h.month:02d}/{h.day:02d}") + " هـ"
    days = rng.choice([1, 2, 3, 5, 7])
    end = d + timedelta(days=days - 1)
    he = Gregorian(end.year, end.month, end.day).to_hijri()
    meta = [("اسم المريض / Patient name", people["patient_ar"]), ("رقم الملف / File no.", people["mrn"]),
            ("رقم الهوية / ID no.", f"SYN-{rng.randint(10**8, 10**9 - 1)}"), ("الجنسية / Nationality", "سعودي"),
            ("تاريخ الزيارة / Visit date", issue), ("القسم / Department", rng.choice(V.CLINICS))]
    body = [Block("heading", text="التوصية / Recommendation"),
            Block("para", text=f"يمنح المريض إجازة مرضية لمدة {to_ar(str(days))} يوم/أيام "
                               f"من تاريخ {issue} إلى تاريخ {to_ar(f'{he.year}/{he.month:02d}/{he.day:02d}')} هـ."),
            Block("para", text="This medical report is issued at the patient's request (synthetic form, fake data).")]
    return FDoc(doc_id=doc_id, kind="sick_leave", document_type="other", language="mixed", rtl=True,
                org_en=hosp[0], org_ar=hosp[1], title="تقرير طبي - إجازة مرضية / MEDICAL REPORT - SICK LEAVE",
                meta=meta, pages=[FPage(body)], doctor=people["doctor"], logo="MOH*",
                stamp="ختم المستشفى", report_date_original=issue, report_date_iso=d.isoformat(),
                report_date_expected=None, hijri=True, traps=["hijri_only", "not_lab_or_rx"])


def build_vaccination(doc_id: str, rng: random.Random) -> FDoc:
    people = random_people(rng)
    hosp = rng.choice(V.HOSPITALS)
    picks = rng.sample(V.VACCINES, k=rng.randint(3, 6))
    for must in (V.VACCINES[7], V.VACCINES[3]):  # always a flu and a pneumococcal entry
        if must not in picks:
            picks[rng.randrange(len(picks))] = must
    d0 = _date(rng)
    rows = []
    for i, (en, ar) in enumerate(picks):
        dd = d0 - timedelta(days=30 * (len(picks) - i))
        rows.append([f"{en} / {ar}", dd.strftime("%Y-%m-%d"), f"Dose {rng.randint(1, 3)}", f"LOT-{rng.randint(1000, 9999)}"])
    printed, expected, hijri = date_text(d0, rng, arabic_digits=False, allow_hijri=True)
    table = Block("table", header=["Vaccine / اللقاح", "Date / التاريخ", "Dose / الجرعة", "Batch / التشغيلة"],
                  rows=rows, classes=["", "", "", ""], ltr=[False, True, True, True])
    meta = [("Name / الاسم", f"{people['patient_en']} / {people['patient_ar']}"), ("ID / الهوية", people["mrn"]),
            ("Issued / تاريخ الإصدار", printed)]
    return FDoc(doc_id=doc_id, kind="vaccination", document_type="other", language="mixed", rtl=False,
                org_en=hosp[0], org_ar=hosp[1], title="سجل التطعيمات / VACCINATION RECORD", meta=meta,
                pages=[FPage([table])], doctor=people["doctor"], logo="VAX", report_date_original=printed,
                report_date_iso=d0.isoformat(), report_date_expected=expected, hijri=hijri,
                traps=["not_lab_or_rx", "vaccines_are_not_medications"])


def build_radiology(doc_id: str, rng: random.Random) -> FDoc:
    people = random_people(rng)
    hosp = rng.choice(V.HOSPITALS)
    exam_en, exam_ar, findings, impression = rng.choice(V.RADIOLOGY)
    arabic = rng.random() < 0.4
    d = _date(rng)
    printed, expected, hijri = date_text(d, rng, arabic_digits=False, allow_hijri=arabic)
    blocks = [Block("heading", text=f"{exam_en} / {exam_ar}" if arabic else exam_en), Block("para", text=findings),
              Block("para", text=impression)]
    if arabic:
        blocks += [Block("para", text=t) for t in V.RADIOLOGY_AR_BODY]
    meta = [("Patient", people["patient_en"]), ("MRN", people["mrn"]), ("Report date", printed),
            ("Radiologist", people["doctor"])]
    return FDoc(doc_id=doc_id, kind="radiology", document_type="radiology_report",
                language="mixed" if arabic else "en", rtl=False, org_en=hosp[0], org_ar=hosp[1] if arabic else None,
                title="RADIOLOGY REPORT" + (" / تقرير الأشعة" if arabic else ""), meta=meta, pages=[FPage(blocks)],
                doctor=people["doctor"], logo="RAD", report_date_original=printed, report_date_iso=d.isoformat(),
                report_date_expected=expected, hijri=hijri)


def build_discharge(doc_id: str, rng: random.Random) -> FDoc:
    people = random_people(rng)
    hosp = rng.choice(V.HOSPITALS)
    arabic = rng.random() < 0.4
    style = Style("a", print_flags=True, arabic_digit_prob=0.0, arabic_name_prob=0.0)
    rows = lab_rows(["glucose", "renal"], style, rng, lang="en")
    lines, meds = [], []
    for _ in range(rng.randint(2, 4)):
        line, med = _med_line(rng, arabic, set(), 1)
        lines.append(f"{len(lines) + 1}) {line}")
        meds.append(med)
    d = _date(rng)
    printed, expected, hijri = date_text(d, rng, arabic_digits=False, allow_hijri=arabic)
    blocks = [Block("para", text="Fictional case prepared for software testing. Admitted for evaluation of "
                                 "hyperglycaemia; discharged in stable condition with clinic follow-up."),
              Block("heading", text="Admission labs"), lab_table(rows, arabic=False),
              Block("heading", text="Discharge medications" + (" / أدوية الخروج" if arabic else "")),
              Block("meds", lines=lines)]
    meta = [("Patient", people["patient_en"]), ("MRN", people["mrn"]), ("Discharge date", printed),
            ("Attending", people["doctor"])]
    return FDoc(doc_id=doc_id, kind="discharge", document_type="discharge_summary",
                language="mixed" if arabic else "en", rtl=False, org_en=hosp[0], org_ar=hosp[1] if arabic else None,
                title="DISCHARGE SUMMARY" + (" / ملخص الخروج" if arabic else ""), meta=meta, pages=[FPage(blocks)],
                doctor=people["doctor"], logo="DS", labs=[lab_truth(r, 1) for _, r in rows], meds=meds,
                report_date_original=printed, report_date_iso=d.isoformat(), report_date_expected=expected,
                hijri=hijri)


def build_non_medical(doc_id: str, rng: random.Random) -> FDoc:
    blocks = [Block("para", text=t) for t in V.NON_MEDICAL]
    return FDoc(doc_id=doc_id, kind="non_medical", document_type="other", language="en", rtl=False,
                org_en="Fictional Café (synthetic)", org_ar=None, title="MENU", meta=[("Table", "7")],
                pages=[FPage(blocks)], doctor="", logo="☕", traps=["non_medical"])
