"""Synthetic documents for the data groups that had no answer-keyed documents (2026-12-07 gap list).

    uv run python -m dataset.f0.gaps --seed 20261207

Writes data/synthetic_gaps/ (same truth format as data/synthetic_f0/). All names and organisations are fictional.
  invoice            6  hospital bill: billed tests ("CBC 120 SAR") are NOT lab results          -> group 13
  insurance          4  insurance pre-approval with an ICD-10 code, no results                   -> group 13
  eye_rx             5  glasses prescription: SPH/CYL/AXIS are NOT lab values or medicines        -> group 11
  referral           3  referral letter                                                           -> group 6
  appointment        2  appointment slip                                                          -> group 7
  multipage5         5  5-6 page lab reports (3 Arabic body)                                      -> group 8
  medbox            10  medicine box photos: name + strength, no frequency (flag expected)        -> group 12
"""

from __future__ import annotations

import argparse
import json
import random
import shutil
import tempfile
from datetime import timedelta
from pathlib import Path

import cv2
import numpy as np
from jinja2 import Environment, FileSystemLoader

from dataset import degrade
from dataset.f0 import builders as B
from dataset.f0 import produce as P
from dataset.f0 import vocab as V
from dataset.generate import sha256
from dataset.spec import random_people, to_ar

OUT = P.REPO / "data" / "synthetic_gaps"
VERSION = "gaps-1.0"

PLAN: list[tuple[str, int, list[str]]] = [
    ("invoice", 8, ["native_pdf", "scanned_pdf", "photo"]),
    ("insurance", 5, ["native_pdf", "photo"]),
    ("eye_rx", 5, ["native_pdf", "photo", "scanned_pdf"]),
    ("referral", 3, ["native_pdf", "photo", "scanned_pdf"]),
    ("appointment", 2, ["photo", "native_pdf"]),
    ("multipage5", 5, ["native_pdf", "native_pdf", "scanned_pdf"]),
    ("medbox", 14, ["photo"]),
]
SERVICES = [("CBC / تعداد الدم الكامل", 120), ("Lipid profile / دهون الدم", 180), ("HbA1c / السكر التراكمي", 150),
            ("Consultation - Internal Medicine / كشف باطنة", 300), ("Chest X-ray / أشعة صدر", 250),
            ("Vitamin D / فيتامين د", 220), ("TSH / الغدة الدرقية", 160), ("ECG / تخطيط القلب", 200)]


def _hosp_people(rng: random.Random) -> tuple[tuple[str, str], dict]:
    return rng.choice(V.HOSPITALS), random_people(rng)


def build_invoice(doc_id: str, rng: random.Random) -> B.FDoc:
    hosp, ppl = _hosp_people(rng)
    lines = rng.sample(SERVICES, k=rng.randint(3, 5))
    sub = sum(p for _, p in lines)
    vat = round(sub * 0.15, 2)
    rows = [[n, "1", f"{p:.2f}", f"{p:.2f}"] for n, p in lines]
    rows += [["Subtotal / المجموع", "", "", f"{sub:.2f}"], ["VAT 15% / ضريبة القيمة المضافة", "", "", f"{vat:.2f}"],
             ["Total (SAR) / الإجمالي", "", "", f"{sub + vat:.2f}"]]
    d = B._date(rng)
    printed, expected, hijri = B.date_text(d, rng, arabic_digits=False, allow_hijri=False)
    table = B.Block("table", header=["Service / الخدمة", "Qty", "Price", "Amount"], rows=rows,
                    classes=["", "", "", ""], ltr=[False, True, True, True])
    meta = [("Invoice no. / رقم الفاتورة", f"INV-SYN-{rng.randint(10000, 99999)}"),
            ("Patient / المريض", f"{ppl['patient_en']} / {ppl['patient_ar']}"), ("MRN", ppl["mrn"]),
            ("Date / التاريخ", printed), ("VAT no.", f"3{rng.randint(10**13, 10**14 - 1)}3 (fictional)")]
    return B.FDoc(doc_id=doc_id, kind="invoice", document_type="other", language="mixed", rtl=False,
                  org_en=hosp[0], org_ar=hosp[1], title="TAX INVOICE / فاتورة ضريبية", meta=meta,
                  pages=[B.FPage([table])], doctor="", logo="SAR", report_date_original=printed,
                  report_date_iso=d.isoformat(), report_date_expected=expected, hijri=hijri,
                  traps=["billed_tests_are_not_results", "prices_are_not_values", "not_lab_or_rx"])


def build_insurance(doc_id: str, rng: random.Random) -> B.FDoc:
    hosp, ppl = _hosp_people(rng)
    svc = rng.sample(SERVICES, k=rng.randint(1, 3))
    code, diag = rng.choice([("E11.9", "Type 2 diabetes mellitus without complications"),
                             ("I10", "Essential (primary) hypertension"), ("J45.909", "Asthma, uncomplicated"),
                             ("M54.5", "Low back pain")])
    d = B._date(rng)
    printed, expected, hijri = B.date_text(d, rng, arabic_digits=False, allow_hijri=False)
    table = B.Block("table", header=["Service / الخدمة", "Requested (SAR)", "Approved (SAR)", "Status / الحالة"],
                    rows=[[n, f"{p:.2f}", f"{p * 0.8:.2f}", "Approved / موافق"] for n, p in svc],
                    classes=["", "", "", ""], ltr=[False, True, True, False])
    meta = [("Insurer / شركة التأمين", "Sample Shield Insurance (fictional)"),
            ("Policy no. / رقم الوثيقة", f"POL-SYN-{rng.randint(100000, 999999)}"),
            ("Member / المؤمن عليه", ppl["patient_en"]), ("Approval date / تاريخ الموافقة", printed),
            ("Diagnosis (ICD-10) / التشخيص", f"{code} - {diag}")]
    return B.FDoc(doc_id=doc_id, kind="insurance", document_type="other", language="mixed", rtl=False,
                  org_en=hosp[0], org_ar=hosp[1], title="PRE-AUTHORIZATION APPROVAL / موافقة مسبقة", meta=meta,
                  pages=[B.FPage([table, B.Block("para", text="Approval valid for 30 days. Co-payment 20%.")])],
                  doctor="", logo="INS", report_date_original=printed, report_date_iso=d.isoformat(),
                  report_date_expected=expected, hijri=hijri,
                  traps=["icd_code_is_not_a_result", "amounts_are_not_values", "not_lab_or_rx"])


def build_eye_rx(doc_id: str, rng: random.Random) -> B.FDoc:
    hosp, ppl = _hosp_people(rng)

    def q(lo: float, hi: float) -> str:
        return f"{rng.choice(np.arange(lo, hi + 0.01, 0.25)):+.2f}"

    rows = []
    for eye in ("OD (Right / يمين)", "OS (Left / يسار)"):
        cyl = q(-2.5, 0)
        rows.append([eye, q(-6, 3), cyl, str(rng.randrange(0, 181, 5)) if cyl != "+0.00" else "",
                     q(0.75, 2.5) if rng.random() < 0.4 else ""])
    d = B._date(rng)
    printed, expected, hijri = B.date_text(d, rng, arabic_digits=False, allow_hijri=True)
    table = B.Block("table", header=["Eye / العين", "SPH", "CYL", "AXIS", "ADD"], rows=rows,
                    classes=["", "val", "val", "val", "val"], ltr=[False, True, True, True, True])
    meta = [("Patient / المريض", ppl["patient_en"]), ("Date / التاريخ", printed),
            ("PD", f"{rng.randint(58, 70)} mm"), ("Clinic", "Ophthalmology / العيون")]
    return B.FDoc(doc_id=doc_id, kind="eye_rx", document_type="other", language="mixed", rtl=False,
                  org_en=hosp[0], org_ar=hosp[1], title="SPECTACLE PRESCRIPTION / وصفة نظارة طبية", meta=meta,
                  pages=[B.FPage([table, B.Block("para", text="Lens: single vision, anti-reflective coating.")])],
                  doctor=ppl["doctor"], logo="EYE", hand=rng.random() < 0.4, report_date_original=printed,
                  report_date_iso=d.isoformat(), report_date_expected=expected, hijri=hijri,
                  traps=["optical_values_are_not_labs", "no_medications"])


def build_referral(doc_id: str, rng: random.Random) -> B.FDoc:
    hosp, ppl = _hosp_people(rng)
    to = rng.choice(["Cardiology / القلب", "Endocrinology / الغدد الصماء", "Orthopedics / العظام"])
    d = B._date(rng)
    printed, expected, hijri = B.date_text(d, rng, arabic_digits=False, allow_hijri=True)
    body = [B.Block("para", text=f"Dear colleague, kindly see this fictional patient in {to.split(' / ')[0]} for "
                                 "further evaluation of the presenting complaint. Relevant history and recent "
                                 "investigations are attached separately. Thank you."),
            B.Block("para", text="عزيزي الزميل، نرجو التكرم بفحص المريض وتقييم حالته. مع الشكر.")]
    meta = [("Patient / المريض", ppl["patient_en"]), ("MRN", ppl["mrn"]), ("Referred to / محول إلى", to),
            ("Date / التاريخ", printed)]
    return B.FDoc(doc_id=doc_id, kind="referral", document_type="other", language="mixed", rtl=False,
                  org_en=hosp[0], org_ar=hosp[1], title="REFERRAL LETTER / خطاب تحويل", meta=meta,
                  pages=[B.FPage(body)], doctor=ppl["doctor"], logo="REF", report_date_original=printed,
                  report_date_iso=d.isoformat(), report_date_expected=expected, hijri=hijri, traps=["not_lab_or_rx"])


def build_appointment(doc_id: str, rng: random.Random) -> B.FDoc:
    hosp, ppl = _hosp_people(rng)
    d = B._date(rng) + timedelta(days=14)
    h = B.Gregorian(d.year, d.month, d.day).to_hijri()
    printed = f"{d.isoformat()} ({to_ar(f'{h.year}/{h.month:02d}/{h.day:02d}')} هـ)"
    meta = [("Patient / المريض", ppl["patient_en"]), ("Clinic / العيادة", rng.choice(V.CLINICS)),
            ("Appointment / الموعد", f"{printed} 10:30"), ("Room / الغرفة", f"B-{rng.randint(1, 40)}")]
    body = [B.Block("para", text="Please arrive 15 minutes early and bring your ID card. / يرجى الحضور قبل الموعد "
                                 "بـ ١٥ دقيقة وإحضار الهوية.")]
    return B.FDoc(doc_id=doc_id, kind="appointment", document_type="other", language="mixed", rtl=False,
                  org_en=hosp[0], org_ar=hosp[1], title="APPOINTMENT SLIP / بطاقة موعد", meta=meta,
                  pages=[B.FPage(body)], doctor="", logo="APT", report_date_original=None,
                  report_date_iso=None, report_date_expected=None,
                  traps=["appointment_date_is_not_report_date", "not_lab_or_rx"])


MEDBOX_HTML = """<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: L; src: url('{latin}'); }} @font-face {{ font-family: A; src: url('{arabic}'); }}
body {{ margin:0; background:#7a6a58; display:flex; align-items:center; justify-content:center; height:100vh; }}
.box {{ width:900px; height:520px; background:{bg}; border-radius:10px; padding:40px 50px; box-sizing:border-box;
  font-family:L, A; color:#1a2430; box-shadow: 18px 18px 0 rgba(0,0,0,.25); position:relative; }}
.band {{ position:absolute; left:0; right:0; top:0; height:70px; background:{accent}; border-radius:10px 10px 0 0; }}
.name {{ font-size:64px; font-weight:700; margin-top:60px; }} .str {{ font-size:46px; color:{accent}; }}
.ar {{ font-family:A; direction:rtl; text-align:right; font-size:40px; margin-top:6px; }}
.small {{ font-size:22px; margin-top:14px; }} .code {{ position:absolute; right:50px; bottom:36px; font-size:20px; }}
.bars {{ position:absolute; left:50px; bottom:30px; height:50px; width:260px;
  background: repeating-linear-gradient(90deg,#000 0 3px,#fff 3px 6px,#000 6px 7px,#fff 7px 11px); }}
</style></head><body><div class="box"><div class="band"></div>
<div class="name">{name}</div><div class="str">{strength} · {count} {form}s</div>
<div class="ar">{ar_name}</div>
<div class="small">{route} use · Demo Pharma Co. (fictional) · Synthetic test package</div>
<div class="bars"></div><div class="code">Batch {batch}<br>MFG {mfg} · EXP {exp}</div></div></body></html>"""
AR_FORM = {"tablet": "أقراص", "capsule": "كبسولات", "syrup": "شراب", "inhaler": "بخاخ", "drops": "قطرة",
           "injection": "حقن", "cream": "كريم"}


def write_medbox(doc_id: str, rng: random.Random, browser, out: Path) -> dict:  # noqa: ANN001
    name, strength, form, route_en, _r, _k = rng.choice([x for x in V.DRUGS if x[1] != "—"])
    generic = name.split("(")[-1].rstrip(")") if "(" in name else name  # generic name only, no brand
    accent, bg = rng.choice([("#1d6fb8", "#f4f7fb"), ("#b8321d", "#fbf5f4"), ("#2c8a4b", "#f3faf5")])
    f = P.HERE / "fonts"
    html = MEDBOX_HTML.format(latin=(f / "NotoSans.ttf").as_uri(), arabic=(f / "NotoSansArabic.ttf").as_uri(),
                              bg=bg, accent=accent, name=generic, strength=strength, form=form,
                              count=rng.choice([10, 20, 30]), ar_name=f"{AR_FORM.get(form, '')} {generic}",
                              route=route_en.capitalize(), batch=f"B{rng.randint(1000, 9999)}",
                              mfg=f"0{rng.randint(1, 9)}/2026", exp=f"0{rng.randint(1, 9)}/2028")
    page = browser.new_page(viewport={"width": 1200, "height": 800})
    try:
        page.set_content(html, wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        png = page.screenshot()
    finally:
        page.close()
    rgb = cv2.cvtColor(cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
    img, _ = degrade.photo(rgb, rng, poor=rng.random() < 0.2)
    dest = out / f"{doc_id}.jpg"
    cv2.imwrite(str(dest), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return {"document_id": doc_id, "dataset": "synthetic_gaps", "file": dest.name, "file_sha256": sha256(dest),
            "group_id": doc_id, "status": "verified", "kind": "medbox",
            "scored_fields": ["document_type", "medications"], "document_type": "other", "language": "mixed",
            "source_format": "photo", "hijri": False, "handwritten": False, "page_count": 1,
            "organization": None, "report_date_original": None, "report_date": None, "report_date_expected": None,
            "results": [], "medications": [{"name": generic, "dosage": strength, "frequency": None, "page": 1}],
            "traps": ["package_not_prescription", "no_frequency_on_box", "expiry_is_not_report_date"],
            "expected": {"needs_review": True, "reasons_any_of": ["medication_missing_dosage_or_frequency"]},
            "generator": {"version": VERSION, "synthetic": True}}


BUILD = {"invoice": build_invoice, "insurance": build_insurance, "eye_rx": build_eye_rx, "referral": build_referral,
         "appointment": build_appointment}


def produce(seed: int, out: Path = OUT) -> list[dict]:
    from playwright.sync_api import sync_playwright

    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    env = Environment(loader=FileSystemLoader(P.HERE / "templates"), autoescape=True)
    truths: list[dict] = []
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        browser = pw.chromium.launch()
        n = 0
        for kind, count, formats in PLAN:
            for i in range(count):
                n += 1
                fmt = formats[i % len(formats)]
                doc_id = f"gap_{n:03d}_{kind}_{fmt}"
                rng = random.Random(f"{seed}-{doc_id}")
                if kind == "medbox":
                    truths.append(write_medbox(doc_id, rng, browser, out))
                    print(f"  {doc_id}")
                    continue
                if kind == "multipage5":
                    d = B.build_lab(doc_id, rng, arabic_body=i < 3, pages=rng.randint(5, 6),
                                    panels=["cbc", "lipid", "glucose", "renal", "liver", "thyroid", "vitamins", "crp",
                                            "lipid_mmol", "glucose_mmol"])
                else:
                    d = BUILD[kind](doc_id, rng)
                pdf = Path(tmp) / f"{doc_id}.pdf"
                P.render_checked(browser, P.render_html(env, d, rng), Path(tmp) / f"{doc_id}.html", pdf)
                pages = len(d.pages)
                if fmt == "native_pdf":
                    f = out / f"{doc_id}.pdf"
                    shutil.copy(pdf, f)
                    P.make_reproducible(f)
                elif fmt == "scanned_pdf":
                    f = out / f"{doc_id}.pdf"
                    P.degrade_pdf(pdf, f, rng)
                else:  # photo: one page
                    f = out / f"{doc_id}.jpg"
                    P.photo_jpg(pdf, f, rng, poor=rng.random() < 0.15)
                    d.labs = [r for r in d.labs if r["page"] == 1]
                    pages = 1
                t = P.truth_of(d, file=f, source_format=fmt, group_id=doc_id, page_count=pages)
                t["dataset"], t["generator"] = "synthetic_gaps", {"version": VERSION, "synthetic": True}
                truths.append(t)
                print(f"  {doc_id:40s} pages={pages} labs={len(d.labs):2d} meds={len(d.meds)}")
        browser.close()
    for t in truths:
        (out / f"{t['document_id']}.truth.json").write_text(json.dumps(t, ensure_ascii=False, indent=2), "utf-8")
    return truths


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261207)
    truths = produce(ap.parse_args(argv).seed)
    print(f"{len(truths)} documents in {OUT.relative_to(P.REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
