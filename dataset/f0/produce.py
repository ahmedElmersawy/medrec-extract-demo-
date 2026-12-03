"""Feature 0 synthetic dataset: 130 documents (+40 HEIC copies) with truth, in data/synthetic_f0/.

    uv run python -m dataset.f0.produce --seed 20261202

Mix (prompt "Extend the part-1 synthetic generator"):
  40 Arabic-body/bilingual lab reports  (10 native PDF, 10 scan, 10 photo, 10 HEIC)
  20 prescriptions AR/EN, mostly handwriting fonts (10 photo, 5 scan, 5 native)
  10 Saudi sick-leave reports (Hijri)    10 vaccination records (incl. flu + pneumococcal)
   5 radiology reports                    5 discharge summaries with medication lists
  15 DOCX (12 lab tables EN/AR, 3 prescription letters)
  10 native multi-page lab PDFs (3-6 pages, repeated headers)
   5 mixed PDFs (digital + scanned pages)  5 broken-text-layer Arabic PDFs (must route to vision)
   5 negatives (encrypted PDF, .doc, zero-byte, 40-page PDF, non-medical)
  + HEIC set: 40 iPhone-style HEIC copies of synthetic photos (same group_id/split as their source)
"""

from __future__ import annotations

import argparse
import io
import json
import random
import shutil
import tempfile
from dataclasses import asdict
from pathlib import Path

import cv2
import numpy as np
import pymupdf
from docx import Document
from docx.oxml import parse_xml
from jinja2 import Environment, FileSystemLoader
from PIL import Image
from pillow_heif import register_heif_opener

from dataset import degrade
from dataset.f0 import builders as B
from dataset.f0.pdfwriters import fix_cmaps, write_rtl_lines
from dataset.generate import _image_pdf, _page_rgb, make_reproducible, sha256
from dataset.render import A4_CSS_PX

register_heif_opener()
HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parent
OUT = REPO / "data" / "synthetic_f0"
VERSION = "f0-1.0"
ACCENTS = [("#1d4e89", "#dde7f3"), ("#256d5a", "#dcefe8"), ("#6b2f6b", "#efe1ef"), ("#7a4a12", "#f4eadb")]
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

PLAN: list[tuple[str, int, list[str]]] = [  # (kind, count, formats cycled)
    ("lab_ar", 40, ["native_pdf"] * 10 + ["scanned_pdf"] * 10 + ["photo"] * 10 + ["heic"] * 10),
    ("rx", 20, ["photo"] * 10 + ["scanned_pdf"] * 5 + ["native_pdf"] * 5),
    ("sick_leave", 10, ["native_pdf"] * 4 + ["scanned_pdf"] * 3 + ["photo"] * 3),
    ("vaccination", 10, ["native_pdf"] * 4 + ["scanned_pdf"] * 3 + ["photo"] * 3),
    ("radiology", 5, ["native_pdf"] * 3 + ["scanned_pdf"] * 2),
    ("discharge", 5, ["native_pdf"] * 3 + ["photo"] * 2),
    ("docx_lab", 12, ["docx"] * 12),
    ("docx_rx", 3, ["docx"] * 3),
    ("multipage", 10, ["native_pdf"] * 10),
    ("mixed", 5, ["mixed_pdf"] * 5),
    ("broken_ar", 5, ["broken_pdf"] * 5),
    ("negative", 5, ["negative"] * 5),
]


def build(kind: str, doc_id: str, rng: random.Random, i: int) -> B.FDoc:
    if kind == "lab_ar":
        return B.build_lab(doc_id, rng, arabic_body=True, pages=1)
    if kind in ("rx", "docx_rx"):
        return B.build_rx(doc_id, rng)
    if kind == "sick_leave":
        return B.build_sick_leave(doc_id, rng)
    if kind == "vaccination":
        return B.build_vaccination(doc_id, rng)
    if kind == "radiology":
        return B.build_radiology(doc_id, rng)
    if kind == "discharge":
        return B.build_discharge(doc_id, rng)
    if kind == "docx_lab":
        return B.build_lab(doc_id, rng, arabic_body=i % 2 == 1, pages=1)
    if kind == "multipage":
        return B.build_lab(doc_id, rng, arabic_body=i >= 8, pages=rng.randint(3, 6),
                           panels=["cbc", "lipid", "glucose", "renal", "liver", "thyroid", "vitamins", "crp"])
    if kind == "mixed":
        return B.build_lab(doc_id, rng, arabic_body=False, pages=rng.randint(3, 4),
                           panels=["cbc", "lipid", "renal", "liver", "thyroid", "vitamins"])
    if kind == "broken_ar":
        return B.build_lab(doc_id, rng, arabic_body=True, pages=1, panels=rng.sample(["cbc", "renal", "liver"], 2),
                           allow_hijri=False)
    raise ValueError(kind)


# ------------------------------------------------------------------------------------------ writers

def render_html(env: Environment, d: B.FDoc, rng: random.Random) -> str:
    accent, th = rng.choice(ACCENTS)
    f = HERE / "fonts"
    return env.get_template("f0_doc.html.j2").render(
        d=d, accent=accent, th_bg=th,
        fonts={"latin": (f / "NotoSans.ttf").as_uri(), "arabic": (f / "NotoSansArabic.ttf").as_uri(),
               "hand_latin": (f / "Caveat.ttf").as_uri(), "hand_arabic": (f / "ArefRuqaa-Regular.ttf").as_uri()})


_OVERFLOW_JS = """() => [...document.querySelectorAll('.page')].map((p, i) => {
  const r = p.getBoundingClientRect(); let maxB = 0;
  p.querySelectorAll('table, .para, .med, h3, .kv').forEach(e => { maxB = Math.max(maxB, e.getBoundingClientRect().bottom); });
  return maxB > r.bottom - 200 ? i + 1 : 0; }).filter(x => x)"""


def render_checked(browser, html: str, html_path: Path, pdf_path: Path) -> None:  # noqa: ANN001
    """HTML -> PDF; FAILS if any page's content runs into the footer or past the page (it would be cut off
    by overflow:hidden but still be in the truth)."""
    html_path.write_text(html, encoding="utf-8")
    page = browser.new_page(viewport={"width": A4_CSS_PX[0], "height": A4_CSS_PX[1]})
    try:
        page.emulate_media(media="print")
        page.goto(html_path.as_uri(), wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        over = page.evaluate(_OVERFLOW_JS)
        if over:
            raise RuntimeError(f"{html_path.stem}: content overflows page(s) {over}")
        page.pdf(path=str(pdf_path), prefer_css_page_size=True, print_background=True)
    finally:
        page.close()


def degrade_pdf(pdf: Path, out: Path, rng: random.Random, pages: set[int] | None = None) -> None:
    """Scanned PDF (all pages, or only `pages` for a mixed PDF: the rest stay digital)."""
    src = pymupdf.open(pdf)
    doc = pymupdf.open()
    for i, page in enumerate(src, start=1):
        if pages is None or i in pages:
            img, _ = degrade.scan(_page_rgb(page, rng.choice([200, 240])), rng)
            ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 90])
            p = doc.new_page(width=595.28, height=841.89)
            p.insert_image(p.rect, stream=buf.tobytes())
        else:
            doc.insert_pdf(src, from_page=i - 1, to_page=i - 1)
    doc.save(out, garbage=4, deflate=True)
    make_reproducible(out)


def photo_jpg(pdf: Path, out: Path, rng: random.Random, poor: bool) -> None:
    rgb = _page_rgb(pymupdf.open(pdf)[0], 200)
    img, _ = degrade.photo(rgb, rng, poor=poor)
    cv2.imwrite(str(out), img, [cv2.IMWRITE_JPEG_QUALITY, 92])


def heic_from_jpg(jpg: Path, out: Path, tag: int) -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location("to_heic", REPO / "scripts" / "datasets" / "to_heic.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    with Image.open(jpg) as im:
        out.write_bytes(mod.make_heic(im, tag, quality=85))


def _rtl(paragraph) -> None:  # noqa: ANN001
    paragraph.paragraph_format.element.get_or_add_pPr().append(parse_xml(f'<w:bidi xmlns:w="{W_NS}"/>'))


def write_docx(d: B.FDoc, out: Path) -> None:
    doc = Document()
    doc.sections[0].header.paragraphs[0].text = d.org_en + (f" / {d.org_ar}" if d.org_ar else "")
    t = doc.add_paragraph(d.title)
    t.runs[0].bold = True
    for k, v in d.meta:
        p = doc.add_paragraph(f"{k}: {v}")
        if d.rtl:
            _rtl(p)
    for page in d.pages:
        for b in page.blocks:
            if b.kind in ("heading", "para"):
                p = doc.add_paragraph(b.text)
                if d.rtl:
                    _rtl(p)
            elif b.kind == "table":
                tbl = doc.add_table(rows=1 + len(b.rows), cols=len(b.header))
                tbl.style = "Table Grid"
                for j, h in enumerate(b.header):
                    tbl.cell(0, j).text = h
                for i, row in enumerate(b.rows, start=1):
                    for j, c in enumerate(row):
                        tbl.cell(i, j).text = c or ""
                if d.rtl:
                    tbl._tbl.tblPr.append(parse_xml(f'<w:bidiVisual xmlns:w="{W_NS}"/>'))
            elif b.kind == "meds":
                doc.add_paragraph("Rx")
                for line in b.lines:
                    doc.add_paragraph(line)
    doc.add_paragraph(d.doctor)
    doc.add_paragraph("Synthetic test document — fictional data")
    doc.core_properties.author = "synthetic"
    buf = io.BytesIO()
    doc.save(buf)
    out.write_bytes(buf.getvalue())


def write_broken_pdf(d: B.FDoc, out: Path, mode: str) -> None:
    """Arabic lab page drawn with PyMuPDF: visually correct, broken text layer.
    mode 'presentation_forms': shaped glyphs in the layer; 'word_order': logical letters, visual word order."""
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    lines = [d.org_ar or d.org_en, "تقرير المختبر", f"تاريخ التقرير {d.report_date_original}", ""]
    for r in d.labs:
        lines.append(f"{r['test_name_raw']}  {r['value_raw']}  {r['unit_raw'] or ''}  {r['ref_range_raw'] or ''}")
    lines += ["", "ملاحظة: هذه وثيقة تجريبية، والبيانات خيالية بالكامل.", "يرجى مراجعة الطبيب المعالج، وإحضار التقرير."]
    write_rtl_lines(page, lines)
    page.insert_text((50, 820), "Synthetic test document - fictional data", fontsize=7, fontname="helv")
    if mode == "word_order":
        doc = fix_cmaps(doc)
    doc.save(out, garbage=4, deflate=True)
    make_reproducible(out)


def write_negative(i: int, out_dir: Path, rng: random.Random) -> tuple[Path, dict]:
    if i == 0:
        p = out_dir / "neg_encrypted.pdf"
        doc = pymupdf.open()
        doc.new_page().insert_text((50, 72), "Fictional lab report (encrypted test file)")
        p.write_bytes(doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="u", owner_pw="o"))
        return p, {"error_code": "encrypted_document", "http_status": 422}
    if i == 1:
        p = out_dir / "neg_legacy.doc"
        p.write_bytes(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + bytes(rng.getrandbits(8) for _ in range(4096)))
        return p, {"error_code": "legacy_doc_unsupported", "http_status": 415}
    if i == 2:
        p = out_dir / "neg_empty.pdf"
        p.write_bytes(b"")
        return p, {"error_code": "empty_file", "http_status": 400}
    if i == 3:
        p = out_dir / "neg_40_pages.pdf"
        doc = pymupdf.open()
        for k in range(40):
            doc.new_page().insert_text((50, 72), f"Fictional page {k + 1} of 40")
        doc.save(p)
        make_reproducible(p)
        return p, {"error_code": "too_many_pages", "http_status": 413}
    raise ValueError(i)


# ------------------------------------------------------------------------------------------ main

def _expected_from_printed(raw: str | None, iso: str | None) -> str | None:
    """D41 expectation from the printed format: ymd / month name -> ISO; dd/mm with day <= 12 -> null."""
    import re

    if not raw:
        return None
    s = raw.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s) or re.search(r"[A-Za-z]{3}", s):
        return iso
    m = re.fullmatch(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", s)
    return iso if m and int(m[1]) > 12 else None


def truth_of(d: B.FDoc, *, file: Path, source_format: str, group_id: str, page_count: int,
             expected: dict | None = None) -> dict:
    return {
        "document_id": d.doc_id, "dataset": "synthetic_f0", "file": file.name, "file_sha256": sha256(file),
        "group_id": group_id, "status": "verified", "kind": d.kind,
        "scored_fields": ["document_type", "language", "report_date", "organization", "labs", "medications"],
        "document_type": d.document_type, "language": d.language, "source_format": source_format,
        "hijri": d.hijri, "handwritten": d.handwritten, "page_count": page_count,
        "organization": d.organization, "report_date_original": d.report_date_original,
        "report_date": d.report_date_iso, "report_date_expected": d.report_date_expected,
        "results": d.labs, "medications": d.meds, "traps": d.traps, "expected": expected or {},
        "generator": {"version": VERSION, "synthetic": True},
    }


def produce(seed: int, out: Path = OUT) -> list[dict]:
    from playwright.sync_api import sync_playwright

    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    env = Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=True)
    truths: list[dict] = []
    photos: list[tuple[Path, dict]] = []
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        browser = pw.chromium.launch()
        n = 0
        for kind, count, formats in PLAN:
            for i in range(count):
                n += 1
                fmt = formats[i % len(formats)]
                doc_id = f"f0_{n:03d}_{kind}_{fmt}"
                rng = random.Random(f"{seed}-{doc_id}")
                if kind == "negative":
                    if i == 4:  # non-medical document: processed normally, expected type "other"
                        d = B.build_non_medical(doc_id, rng)
                    else:
                        path, exp = write_negative(i, out, rng)
                        final = out / f"{doc_id}{path.suffix}"
                        path.rename(final)
                        truths.append({"document_id": doc_id, "dataset": "synthetic_f0", "file": final.name,
                                       "file_sha256": sha256(final), "group_id": doc_id, "status": "verified",
                                       "kind": "negative", "scored_fields": ["expected_error"],
                                       "document_type": None, "language": "en", "source_format":
                                       {".pdf": "native_pdf", ".doc": "doc"}.get(final.suffix, "other"),
                                       "hijri": False, "handwritten": False, "page_count": 0, "results": [],
                                       "medications": [], "traps": ["negative"], "expected": exp,
                                       "generator": {"version": VERSION, "synthetic": True}})
                        continue
                else:
                    d = build(kind, doc_id, rng, i)
                if fmt in ("photo", "heic") and len(d.pages) > 1:  # a photo shows ONE page: keep its content only
                    d.pages = d.pages[:1]
                    d.labs = [r for r in d.labs if r["page"] == 1]
                    d.meds = [m for m in d.meds if m["page"] == 1]
                pdf = Path(tmp) / f"{doc_id}.pdf"
                if fmt not in ("docx", "broken_pdf"):
                    render_checked(browser, render_html(env, d, rng), Path(tmp) / f"{doc_id}.html", pdf)
                pages = len(d.pages)
                expected: dict = {}
                if fmt == "native_pdf" or kind == "negative":
                    f = out / f"{doc_id}.pdf"
                    shutil.copy(pdf, f)
                    make_reproducible(f)
                    if kind == "negative":
                        expected = {"document_type": "other", "needs_review": True}
                elif fmt == "scanned_pdf":
                    f = out / f"{doc_id}.pdf"
                    degrade_pdf(pdf, f, rng)
                elif fmt == "mixed_pdf":
                    f = out / f"{doc_id}.pdf"
                    scanned = {2} | ({4} if pages >= 4 else set())
                    degrade_pdf(pdf, f, rng, pages=scanned)
                    expected = {"branches": ["vision" if p in scanned else "pdf_text" for p in range(1, pages + 1)]}
                elif fmt in ("photo", "heic"):
                    jpg = out / f"{doc_id}.jpg"
                    photo_jpg(pdf, jpg, rng, poor=rng.random() < 0.15)
                    if fmt == "heic":
                        f = out / f"{doc_id}.heic"
                        heic_from_jpg(jpg, f, [1, 3, 6, 8][i % 4])
                        jpg.unlink()
                    else:
                        f = jpg
                elif fmt == "docx":
                    f = out / f"{doc_id}.docx"
                    d.hand, d.handwritten = False, False  # typed in Word
                    d.traps = [x for x in d.traps if x != "handwriting"]
                    write_docx(d, f)
                    pages = 1
                    for r in d.labs:
                        r["page"] = 1
                    for m in d.meds:
                        m["page"] = 1
                elif fmt == "broken_pdf":
                    f = out / f"{doc_id}.pdf"
                    write_broken_pdf(d, f, "presentation_forms" if i < 3 else "word_order")
                    pages = 1
                    for r in d.labs:  # everything is drawn on the single page
                        r["page"] = 1
                    expected = {"branches": ["vision"], "reasons_any_of": ["presentation_forms", "reversed_word_order"]}
                    d.traps.append("broken_text_layer")
                else:
                    raise ValueError(fmt)
                t = truth_of(d, file=f, source_format=fmt if fmt not in ("mixed_pdf", "broken_pdf") else "native_pdf",
                             group_id=doc_id, page_count=pages, expected=expected)
                if fmt == "mixed_pdf":
                    t["source_format"] = "mixed_pdf"
                truths.append(t)
                if fmt == "photo":
                    photos.append((f, t))
                elif fmt == "scanned_pdf":  # page 1 of a scan as a further HEIC source
                    jpg = Path(tmp) / f"{doc_id}_p1.jpg"
                    cv2.imwrite(str(jpg), cv2.cvtColor(_page_rgb(pymupdf.open(f)[0], 150), cv2.COLOR_RGB2BGR))
                    if pages == 1:
                        photos.append((jpg, t))
                print(f"  {doc_id:40s} pages={pages} labs={len(d.labs):2d} meds={len(d.meds)}")
        browser.close()
        # HEIC set: 40 iPhone-style copies of synthetic photos (part-1 photos included); same group as the source
        p1 = REPO / "data" / "synthetic"
        for jpg in sorted(p1.glob("*.jpg")):
            t1 = json.loads((p1 / f"{jpg.stem}.truth.json").read_text(encoding="utf-8"))
            photos.append((jpg, {"document_id": t1["document_id"], "dataset": "synthetic", "group_id": t1["document_id"],
                                 "_part1": t1}))
        rng = random.Random(f"{seed}-heic")
        for k, (src, t) in enumerate(rng.sample(photos, k=min(40, len(photos)))):
            tag = [1, 3, 6, 8][k % 4]
            doc_id = f"heic_{k + 1:02d}_{t['document_id']}_o{tag}"
            f = out / f"{doc_id}.heic"
            heic_from_jpg(src, f, tag)
            if "_part1" in t:
                base = {"document_id": doc_id, "dataset": "synthetic_f0", "group_id": t["group_id"], "status": "verified",
                        "kind": "lab", "part1_truth": t["_part1"]["document_id"],
                        "scored_fields": ["labs", "report_date"], "document_type": "laboratory_report",
                        "language": "mixed" if t["_part1"]["lang"] == "ar_en" else "en", "hijri": False,
                        "handwritten": False, "page_count": 1, "organization": t["_part1"]["lab_name"],
                        "report_date_original": t["_part1"]["report_date_raw"], "report_date": t["_part1"]["report_date"],
                        "report_date_expected": _expected_from_printed(t["_part1"]["report_date_raw"],
                                                                   t["_part1"]["report_date"]),
                    "results": t["_part1"]["results"], "medications": [], "traps": []}
            else:
                base = {k2: v for k2, v in t.items()}
                base["document_id"] = doc_id
            base.update({"file": f.name, "file_sha256": sha256(f), "source_format": "heic",
                         "derived_from": t["document_id"], "exif_orientation": tag,
                         "generator": {"version": VERSION, "synthetic": True}})
            truths.append(base)


    for t in truths:
        (out / f"{t['document_id']}.truth.json").write_text(json.dumps(t, ensure_ascii=False, indent=2), "utf-8")
    (out / "manifest.json").write_text(json.dumps({"seed": seed, "version": VERSION, "documents": [
        {k: t.get(k) for k in ("document_id", "file", "kind", "source_format", "language", "group_id")}
        for t in truths]}, ensure_ascii=False, indent=2), "utf-8")
    return truths


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261202)
    args = ap.parse_args(argv)
    truths = produce(args.seed)
    print(f"{len(truths)} documents in {OUT.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
