"""Generate the synthetic dataset: documents + *.truth.json + manifest.json + preview.png.

    uv run python -m dataset.generate --seed 42
    uv run python -m dataset.generate --seed 7 --mix digital_en=2,photo=1

All people, labs and values are fictional. Every page says so in its footer.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import shutil
import tempfile
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import cv2
import numpy as np
import pymupdf as fitz
from jinja2 import Environment, FileSystemLoader

from dataset import degrade
from dataset.render import render_pdf
from dataset.spec import (
    PANEL_TITLES,
    PANELS,
    Page,
    Report,
    Row,
    Section,
    Style,
    T,
    make_row,
    random_dates,
    random_people,
    to_ar,
)

HERE = Path(__file__).resolve().parent
_AR_BACK = str.maketrans("٠١٢٣٤٥٦٧٨٩٫", "0123456789.")
REPO = HERE.parent
GENERATOR_VERSION = "1.0"

DEFAULT_MIX = {"digital_en": 5, "digital_ar_en": 4, "scanned": 5, "photo": 5, "multipage": 3, "text_heavy": 3}


@dataclass
class DocPlan:
    doc_type: str
    medium: str  # digital | scanned | photo
    lang: str  # en | ar_en
    panels: list[str] = field(default_factory=list)
    style: str = "a"
    traps: list[str] = field(default_factory=list)
    narrative: str | None = None  # discharge_en | radiology_en | discharge_ar
    poor: bool = False
    stamp: bool = False


# Per-type variants; the mix takes the first N of each list (cycling if N is larger).
VARIANTS: dict[str, list[DocPlan]] = {
    "digital_en": [
        DocPlan("digital_en", "digital", "en", ["cbc"], "a", ["printed_H_flag"]),
        DocPlan("digital_en", "digital", "en", ["lipid_mmol", "glucose_mmol"], "b", ["mmol_units"]),
        DocPlan("digital_en", "digital", "en", ["glucose", "crp"], "c", ["less_than_0_5"]),
        DocPlan("digital_en", "digital", "en", ["thyroid"], "a"),
        DocPlan("digital_en", "digital", "en", ["vitamins"], "b", stamp=True),
    ],
    "digital_ar_en": [
        DocPlan("digital_ar_en", "digital", "ar_en", ["cbc"], "a"),
        DocPlan("digital_ar_en", "digital", "ar_en", ["lipid", "glucose"], "b", ["hijri_date"]),
        DocPlan("digital_ar_en", "digital", "ar_en", ["thyroid", "vitamins"], "c", stamp=True),
        DocPlan("digital_ar_en", "digital", "ar_en", ["renal", "liver"], "a"),
    ],
    "scanned": [
        DocPlan("scanned", "scanned", "en", ["cbc"], "a", ["ocr_13_5"]),
        DocPlan("scanned", "scanned", "en", ["lipid"], "c"),
        DocPlan("scanned", "scanned", "ar_en", ["renal"], "a", stamp=True),
        DocPlan("scanned", "scanned", "en", ["thyroid", "vitamins"], "b", ["decimal_comma"]),
        DocPlan("scanned", "scanned", "ar_en", ["liver"], "b"),
    ],
    "photo": [
        DocPlan("photo", "photo", "en", ["cbc"], "b"),
        DocPlan("photo", "photo", "ar_en", ["glucose"], "a"),
        DocPlan("photo", "photo", "en", ["lipid"], "a", stamp=True),
        DocPlan("photo", "photo", "en", ["vitamins"], "c", ["poor_photo"], poor=True),
        DocPlan("photo", "photo", "ar_en", ["thyroid"], "b", ["poor_photo"], poor=True),
    ],
    "multipage": [
        DocPlan("multipage", "digital", "en", ["cbc", "lipid", "renal", "liver"], "a", ["table_continues", "blank_page"]),
        DocPlan("multipage", "digital", "ar_en", ["cbc", "thyroid", "renal", "liver"], "b", ["table_continues"]),
        DocPlan("multipage", "scanned", "en", ["cbc", "lipid", "glucose", "renal"], "c", ["table_continues"]),
    ],
    "text_heavy": [
        DocPlan("text_heavy", "digital", "en", narrative="discharge_en"),
        DocPlan("text_heavy", "digital", "en", narrative="radiology_en"),
        DocPlan("text_heavy", "digital", "ar_en", narrative="discharge_ar"),
    ],
}

STYLE_COLUMNS = {
    "a": [("name", "Test"), ("value", "Result"), ("flag", "Flag"), ("unit", "Units"), ("range", "Reference Range")],
    "b": [("name", "Test"), ("value", "Result"), ("unit", "Units"), ("range", "Reference Interval")],
    "c": [("name", "Investigation"), ("value", "Value"), ("range", "Normal Range"), ("unit", "Unit"), ("flag", "")],
}
AR_COLUMN_LABELS = {"name": "الفحص / Test", "value": "النتيجة / Result", "flag": "علامة / Flag",
                    "unit": "الوحدة / Unit", "range": "المعدل الطبيعي / Range"}
ACCENTS = [("#1d4e89", "#dde7f3"), ("#256d5a", "#dcefe8"), ("#6b2f6b", "#efe1ef"), ("#7a4a12", "#f4eadb")]
FORCED = {"printed_H_flag": ("wbc", "13.8"), "less_than_0_5": ("crp", "<0.5"), "ocr_13_5": ("hemoglobin", "13.5")}


def make_style(plan: DocPlan, rng: random.Random) -> Style:
    st = Style(name=plan.style, print_flags=plan.style in ("a", "c"))
    if plan.style == "c":
        st.flag_symbols = ("*", "*")
    st.range_sep = rng.choice([" - ", "-", " – "])
    st.decimal_comma = "decimal_comma" in plan.traps
    if plan.lang == "ar_en":
        st.arabic_digit_prob = rng.choice([0.25, 0.5])
        st.arabic_name_prob = rng.choice([0.3, 0.5])
    return st


def table_pages(sections: list[Section], first_cap: int, cap: int) -> list[Page]:
    pages: list[Page] = [Page("table")]
    room = first_cap
    for s in sections:
        rows, cont = list(s.rows), False
        while rows:
            if room <= 1:  # don't start a section with < 2 rows of space
                pages.append(Page("table"))
                room = cap
            take = rows[:room]
            pages[-1].sections.append(Section(s.title_en, s.title_ar, take, continued=cont))
            rows, room, cont = rows[room:], room - len(take) - 2, True
    return pages


def narrative_pages(kind: str, style: Style, rng: random.Random, n: list[int]) -> list[Page]:
    def row(c: str, with_range: bool = True) -> Row:
        t = next(t for p in PANELS.values() for t in p if t.canonical == c)
        n[0] += 1
        return make_row(f"r{n[0]}", t, style, rng, with_range=with_range, abnormal_prob=0.35)

    egfr = T("egfr", "eGFR", "معدل الترشيح الكبيبي", "mL/min/1.73m²", "gt", 60, None, 0)
    if kind == "discharge_en":
        paras = [
            [("Fictional case prepared for software testing. The patient was admitted for evaluation of fatigue "
             "and intermittent dizziness of two weeks' duration. Vital signs were stable throughout the stay.")],
            ["Admission laboratory work showed ", row("hemoglobin"), ", ", row("wbc"), " and ", row("platelets"),
             ". Repeat testing on day two was not required."],
            ["Renal function: ", row("creatinine"), " with ", row("potassium"), ". ", row("sodium", False),
             " was recorded on the point-of-care analyser."],
            [("The patient was discharged in stable condition with a follow-up appointment in the outpatient clinic. "
             "Medication reconciliation was completed by the ward pharmacist.")],
        ]
        return [Page("narrative", paragraphs=paras, narrative_title="DISCHARGE SUMMARY")]
    if kind == "radiology_en":
        n[0] += 1
        e = make_row(f"r{n[0]}", egfr, style, rng, with_range=False, abnormal_prob=0.0)
        paras = [
            ["Examination: CT abdomen and pelvis with intravenous contrast (fictional report for software testing)."],
            ["Clinical information: abdominal discomfort. Pre-contrast renal check: ", row("creatinine"), "; ", e,
             ". Contrast was administered without immediate complication."],
            [("Findings: The liver, spleen and pancreas are of normal size and attenuation. No focal lesion is "
             "identified. The kidneys enhance symmetrically. No free fluid. Bowel loops are unremarkable.")],
            ["Impression: No acute abnormality on this synthetic study."],
        ]
        return [Page("narrative", paragraphs=paras, narrative_title="RADIOLOGY REPORT")]
    paras = [
        ["حالة خيالية معدة لاختبار البرمجيات. تم تنويم المريض لتقييم ارتفاع سكر الدم ومتابعة الحالة العامة."],
        ["نتائج التحاليل عند الدخول: ", row("hba1c"), " و ", row("glucose_fasting"), "، كما تم قياس ", row("creatinine"), "."],
        ["تم خروج المريض بحالة مستقرة مع موعد متابعة في العيادة الخارجية."],
    ]
    return [Page("narrative", paragraphs=paras, narrative_title="ملخص الخروج — DISCHARGE SUMMARY")]


def build_report(idx: int, plan: DocPlan, seed: int) -> Report:
    rng = random.Random(f"{seed}-{idx}-{plan.doc_type}")
    style = make_style(plan, rng)
    people = random_people(rng)
    coll, rep = random_dates(rng)
    date_fmt = "%d/%m/%Y" if plan.lang == "ar_en" else rng.choice(["%d/%m/%Y", "%Y-%m-%d", "%d %b %Y", "%d-%m-%Y"])
    n = [0]
    if plan.narrative:
        pages = narrative_pages(plan.narrative, style, rng, n)
    else:
        forced = dict(FORCED[t] for t in plan.traps if t in FORCED)
        sections = []
        for p in plan.panels:
            rows = []
            for t in PANELS[p]:
                n[0] += 1
                rows.append(make_row(f"r{n[0]}", t, style, rng, force_value=forced.get(t.canonical), lang=plan.lang))
            sections.append(Section(*PANEL_TITLES[p], rows))
        caps = (14, 22) if plan.doc_type == "multipage" else (40, 40)
        pages = table_pages(sections, *caps)
        if "blank_page" in plan.traps:
            pages.append(Page("blank"))
    suffix = "" if plan.doc_type.endswith(plan.lang) else f"_{plan.lang}"
    doc_id = f"{idx:02d}_{plan.doc_type}{suffix}"
    r = Report(doc_id=doc_id, doc_type=plan.doc_type, medium=plan.medium, lang=plan.lang, style=style,
               collection=coll, report=rep, date_fmt=date_fmt, pages=pages, traps=list(plan.traps),
               photo_quality="poor" if plan.poor else "ok", **people)
    if "hijri_date" in plan.traps:
        from hijridate import Gregorian

        h = Gregorian(rep.year, rep.month, rep.day).to_hijri()
        r.hijri_line = to_ar(f"{h.year}/{h.month:02d}/{h.day:02d}") + " هـ"
    return r


def render_html(env: Environment, r: Report, rng: random.Random, stamp: bool) -> str:
    cols = [{"key": k, "label": AR_COLUMN_LABELS[k] if r.lang == "ar_en" and lbl else lbl}
            for k, lbl in STYLE_COLUMNS[r.style.name]]
    if not r.style.print_flags:
        cols = [c for c in cols if c["key"] != "flag"]
    accent, th = rng.choice(ACCENTS)
    return env.get_template("report.html.j2").render(
        r=r, columns=cols, accent=accent, th_bg=th, stamp=stamp,
        collection_raw=r.date_str(r.collection), report_raw=r.date_str(r.report),
        order_no=f"ORD-{rng.randint(10000000, 99999999)}",
        font_latin=(HERE / "fonts" / "NotoSans.ttf").as_uri(),
        font_arabic=(HERE / "fonts" / "NotoSansArabic.ttf").as_uri(),
    )


def _page_rgb(page: fitz.Page, dpi: int) -> np.ndarray:
    pix = page.get_pixmap(dpi=dpi, alpha=False)
    return np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, 3).copy()


def _image_pdf(pages: list[np.ndarray], out: Path) -> None:
    doc = fitz.open()
    for img in pages:
        _ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 92])
        page = doc.new_page(width=595.28, height=841.89)
        page.insert_image(page.rect, stream=buf.tobytes())
    doc.save(out, garbage=4, deflate=True)


def make_reproducible(pdf: Path) -> None:
    """Pin metadata dates and the trailer ID so the same seed gives byte-identical PDFs."""
    doc = fitz.open(pdf)
    doc.set_metadata({"producer": "medrec synthetic generator", "creator": "medrec synthetic generator",
                      "creationDate": "D:20260101000000Z", "modDate": "D:20260101000000Z",
                      "title": pdf.stem, "author": "synthetic", "subject": "fictional test data"})
    doc.xref_set_key(-1, "ID", "null")
    data = doc.tobytes(garbage=4, deflate=True, no_new_id=True)
    doc.close()
    pdf.write_bytes(data)


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def generate(out_dir: Path, seed: int, mix: dict[str, int]) -> list[dict]:
    from playwright.sync_api import sync_playwright

    out_dir.mkdir(parents=True, exist_ok=True)
    for old in list(out_dir.glob("*.pdf")) + list(out_dir.glob("*.jpg")) + list(out_dir.glob("*.truth.json")):
        old.unlink()
    env = Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=True)
    plans = [VARIANTS[t][i % len(VARIANTS[t])] for t, k in mix.items() for i in range(k)]
    manifest = []
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        browser = pw.chromium.launch()
        for idx, plan in enumerate(plans, start=1):
            r = build_report(idx, plan, seed)
            rng = random.Random(f"{seed}-{idx}-render")
            html = render_html(env, r, rng, plan.stamp)
            digital_pdf = Path(tmp) / f"{r.doc_id}.pdf"
            boxes = render_pdf(browser, html, Path(tmp) / f"{r.doc_id}.html", digital_pdf)
            rows = r.rows()
            if any(row.range_raw and row.range_raw != row.range_raw.translate(_AR_BACK) for row in rows):
                r.traps.append("arabic_digit_range_rtl")
            if plan.lang == "ar_en" and plan.medium == "digital":
                r.traps.append("rtl_text_layer_visual_order")  # Chromium text layer stores Arabic visually
            for row in rows:
                b = boxes.get(row.tid)
                row.bbox = b[1:] if b else None

            if plan.medium == "digital":
                out = out_dir / f"{r.doc_id}.pdf"
                shutil.copy(digital_pdf, out)
                make_reproducible(out)
            else:
                src = fitz.open(digital_pdf)
                imgs = []
                for pno, page in enumerate(src, start=1):
                    rgb = _page_rgb(page, rng.choice([200, 240, 300]) if plan.medium == "scanned" else 200)
                    if plan.medium == "scanned":
                        img, M = degrade.scan(rgb, rng, harsh="ocr_13_5" in plan.traps)
                    else:
                        img, M = degrade.photo(rgb, rng, poor=plan.poor)
                    imgs.append(img)
                    for row in rows:
                        if row.page == pno and row.bbox:
                            row.bbox = degrade.map_box(row.bbox, M, (rgb.shape[1], rgb.shape[0]),
                                                       (img.shape[1], img.shape[0]))
                if plan.medium == "scanned":
                    out = out_dir / f"{r.doc_id}.pdf"
                    _image_pdf(imgs, out)
                    make_reproducible(out)
                else:
                    out = out_dir / f"{r.doc_id}.jpg"
                    cv2.imwrite(str(out), imgs[0], [cv2.IMWRITE_JPEG_QUALITY, 95])

            truth = {
                "document_id": r.doc_id, "file": out.name, "file_sha256": sha256(out),
                "doc_type": r.doc_type, "medium": r.medium, "lang": r.lang, "page_count": len(r.pages),
                "blank_pages": [i for i, p in enumerate(r.pages, 1) if p.kind == "blank"],
                "report_date_raw": r.date_str(r.report), "report_date": r.report.isoformat(),
                "collection_date_raw": r.date_str(r.collection), "collection_date": r.collection.isoformat(),
                "lab_name": r.lab_en, "traps": r.traps, "photo_quality": r.photo_quality,
                "has_stamp": plan.stamp, "style": r.style.name,
                "results": [row.truth() for row in rows],
                "generator": {"seed": seed, "version": GENERATOR_VERSION, "synthetic": True},
            }
            (out_dir / f"{r.doc_id}.truth.json").write_text(json.dumps(truth, ensure_ascii=False, indent=2), "utf-8")
            manifest.append({k: truth[k] for k in ("document_id", "file", "doc_type", "medium", "lang", "page_count",
                                                   "traps", "file_sha256")} | {"n_results": len(rows)})
            print(f"  {r.doc_id:28s} {out.suffix[1:]:3s} pages={len(r.pages)} results={len(rows):2d} "
                  f"traps={','.join(r.traps) or '-'}")
        browser.close()
    (out_dir / "manifest.json").write_text(
        json.dumps({"seed": seed, "generator_version": GENERATOR_VERSION, "generated": date.today().isoformat(),
                    "documents": manifest}, ensure_ascii=False, indent=2), "utf-8")
    contact_sheet(out_dir, manifest, out_dir / "preview.png")
    return manifest


def first_page_image(path: Path, width: int) -> np.ndarray:
    if path.suffix == ".jpg":
        img = cv2.cvtColor(cv2.imread(str(path)), cv2.COLOR_BGR2RGB)
    else:
        doc = fitz.open(path)
        img = _page_rgb(doc[0], 60)
    return cv2.resize(img, (width, int(img.shape[0] * width / img.shape[1])), interpolation=cv2.INTER_AREA)


def contact_sheet(out_dir: Path, manifest: list[dict], out: Path, cols: int = 5, tw: int = 300) -> None:
    th = int(tw * 1.414)
    rows = (len(manifest) + cols - 1) // cols
    sheet = np.full((rows * (th + 34) + 10, cols * (tw + 10) + 10, 3), 235, np.uint8)
    for i, m in enumerate(manifest):
        img = first_page_image(out_dir / m["file"], tw)[:th]
        y, x = 10 + (i // cols) * (th + 34), 10 + (i % cols) * (tw + 10)
        sheet[y:y + img.shape[0], x:x + tw] = img
        cv2.putText(sheet, m["document_id"], (x, y + th + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (20, 20, 20), 1,
                    cv2.LINE_AA)
    cv2.imwrite(str(out), cv2.cvtColor(sheet, cv2.COLOR_RGB2BGR))


def parse_mix(s: str | None) -> dict[str, int]:
    mix = dict(DEFAULT_MIX)
    if s:
        mix = {k: 0 for k in mix}
        for part in s.split(","):
            k, v = part.split("=")
            if k not in DEFAULT_MIX:
                raise SystemExit(f"unknown doc type {k!r}; choose from {sorted(DEFAULT_MIX)}")
            mix[k] = int(v)
    return mix


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--mix", help="e.g. digital_en=5,digital_ar_en=4,scanned=5,photo=5,multipage=3,text_heavy=3")
    ap.add_argument("--out", type=Path, default=REPO / "data" / "synthetic")
    args = ap.parse_args(argv)
    mix = parse_mix(args.mix)
    print(f"Generating {sum(mix.values())} synthetic documents (seed={args.seed}) -> {args.out}")
    manifest = generate(args.out, args.seed, mix)
    print(f"Done: {len(manifest)} documents, {sum(m['n_results'] for m in manifest)} truth results, "
          f"preview -> {args.out / 'preview.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
