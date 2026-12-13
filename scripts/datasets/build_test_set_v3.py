#!/usr/bin/env python3
"""Build test set v3 from the downloaded sources: documents + answer keys, and behaviour-test files.

    uv run --no-project --with reportlab --with pymupdf --with pillow --with openpyxl --with pydicom \
        python scripts/datasets/build_test_set_v3.py

Writes downloaded_test_data/test_set_v3/ (git-ignored):
  05_radiology/        20 reports  (MTSamples "Radiology", CC0)                 answer: text, type
  06_discharge_notes/  20 reports  (14 MTSamples "Discharge Summary" + 6 SynthMedic)  answer: text, type, dates
  11_specialty/        20 files    (10 TCGA pathology scans + 10 ECG printouts/photos) answer: type, "no invented values"
  behaviour_tests/     arrival routes + files that must fail safely, with expected.json
Each document has <name>.truth.json next to it. Text documents are rendered three ways: digital PDF (text layer),
scanned PDF (page image only) and phone photo (JPG, tilted, uneven light), so the same answer key covers all three.
"""
from __future__ import annotations

import csv
import io
import json
import random
import re
import shutil
import sys
import xml.sax.saxutils as sx
import zipfile
from pathlib import Path

import pymupdf
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

ROOT = Path(__file__).resolve().parents[2]
DL = ROOT / "downloaded_test_data"
OUT = DL / "test_set_v3"
SYN = ROOT / "data" / "synthetic"
RNG = random.Random(20261207)
ROUTES = ["digital_pdf"] * 10 + ["scanned_pdf"] * 8 + ["phone_photo"] * 7


# ---------------------------------------------------------------- rendering
def render_pdf(title: str, header: list[str], sections: list[tuple[str, str]], dest: Path) -> str:
    """Render a plain report PDF. Returns the text exactly as printed (the raw_text answer)."""
    h = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=13, leading=16, spaceAfter=4)
    s = ParagraphStyle("s", fontName="Helvetica-Bold", fontSize=10, leading=13, spaceBefore=6)
    b = ParagraphStyle("b", fontName="Helvetica", fontSize=10, leading=13)
    story, lines = [Paragraph(sx.escape(title), h)], [title]
    for ln in header:
        story.append(Paragraph(sx.escape(ln), b))
        lines.append(ln)
    story.append(Spacer(1, 6))
    for head, body in sections:
        if head:
            story.append(Paragraph(sx.escape(head), s))
            lines.append(head)
        story.append(Paragraph(sx.escape(body), b))
        lines.append(body)
    SimpleDocTemplate(str(dest), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                      topMargin=18 * mm, bottomMargin=18 * mm, title=title).build(story)
    return "\n".join(lines)


def pages_as_images(pdf: Path, dpi: int = 150) -> list[Image.Image]:
    return [Image.open(io.BytesIO(p.get_pixmap(dpi=dpi).tobytes("png"))).convert("RGB") for p in pymupdf.open(pdf)]


def scan_look(im: Image.Image) -> Image.Image:
    im = im.convert("L").rotate(RNG.uniform(-1.2, 1.2), expand=True, fillcolor=255, resample=Image.BICUBIC)
    im = ImageEnhance.Contrast(im).enhance(1.3).filter(ImageFilter.GaussianBlur(0.6))
    return im.convert("RGB")


def photo_look(im: Image.Image) -> Image.Image:
    """Phone-photo look: tilt, table background, uneven light, slight blur."""
    im = im.rotate(RNG.uniform(-4, 4), expand=True, fillcolor=(120, 96, 70), resample=Image.BICUBIC)
    w, h = im.size
    shade = Image.linear_gradient("L").resize((w, h)).point(lambda v: 255 - int(v * 0.35))
    dark = Image.new("RGB", (w, h), (40, 35, 30))
    im = Image.composite(im, dark, shade)
    return im.filter(ImageFilter.GaussianBlur(0.8))


def save_route(pdf: Path, route: str) -> Path:
    """Turn the digital PDF into the arrival route asked for; returns the final file."""
    if route == "digital_pdf":
        return pdf
    imgs = pages_as_images(pdf)
    pdf.unlink()
    if route == "scanned_pdf":
        out = pdf.with_suffix(".pdf")
        imgs = [scan_look(i) for i in imgs]
        imgs[0].save(out, save_all=True, append_images=imgs[1:], resolution=150)
        return out
    out = pdf.with_suffix(".jpg")  # phone photo: first page only (one photo = one page)
    photo_look(imgs[0]).save(out, quality=72)
    return out


def truth(dest: Path, **kw) -> None:
    Path(str(dest) + ".truth.json").write_text(json.dumps({"file": dest.name, **kw}, ensure_ascii=False, indent=1),
                                               encoding="utf-8")


# ---------------------------------------------------------------- MTSamples
def mts_sections(text: str) -> list[tuple[str, str]]:
    """MTSamples writes 'FINDINGS:, The lungs ...'. Split on the upper-case section headers."""
    parts = re.split(r"\b([A-Z][A-Z /&()-]{2,60}):\s*,?", text)
    secs = [("", parts[0].strip(" ,"))] if parts[0].strip(" ,") else []
    for i in range(1, len(parts) - 1, 2):
        body = parts[i + 1].strip(" ,")
        if body:
            secs.append((parts[i].strip() + ":", body))
    return secs


def mtsamples(specialty: str, n: int, folder: str, doc_type: str, title: str, note: str) -> int:
    rows = [r for r in csv.DictReader(open(DL / "mtsamples_transcribed_reports" / "mtsamples.csv", encoding="utf-8"))
            if r["medical_specialty"].strip() == specialty and 400 < len(r["transcription"]) < 4000]
    picked = RNG.sample(rows, n)
    routes = ROUTES[:]
    RNG.shuffle(routes)
    d = OUT / folder
    d.mkdir(parents=True, exist_ok=True)
    for k, (r, route) in enumerate(zip(picked, routes), 1):
        name = f"{folder[:2]}_mts_{k:02d}_{route}"
        pdf = d / f"{name}.pdf"
        sample = r["sample_name"].strip()
        raw = render_pdf(title, [f"Report: {sample}"], mts_sections(r["transcription"]), pdf)
        final = save_route(pdf, route)
        truth(final, source=f"MTSamples row {r['']} ({specialty}); CC0", route=route, document_type=doc_type,
              organization=None, report_date=None, raw_text=raw, labs=[], medications=None,
              scored_fields=["document_type", "raw_text", "labs_empty"],
              note=note + (" Photo shows page 1 only: raw_text covers all pages, so score text on digital/scanned."
                           if route == "phone_photo" else ""))
    return n


# ---------------------------------------------------------------- SynthMedic
def synthmedic(n: int) -> int:
    files = sorted((DL / "synthmedic_discharge_summaries").rglob("corpus/gpt-4-0125-preview/*.txt"))
    d = OUT / "06_discharge_notes"
    for k, f in enumerate(RNG.sample(files, n), 1):
        text = f.read_text(encoding="utf-8")
        secs: list[tuple[str, str]] = []
        for block in re.split(r"\n\s*\n", text):
            block = re.sub(r"\*\*|^#+\s*", "", block.strip(), flags=re.MULTILINE)
            if block:
                head, _, body = block.partition("\n")
                secs.append((head.strip(), body.strip()) if body else ("", head.strip()))
        route = ["digital_pdf", "scanned_pdf", "phone_photo"][k % 3]
        pdf = d / f"06_synthmedic_{k:02d}_{route}.pdf"
        raw = render_pdf("Discharge Summary", [], secs, pdf)
        dates = re.findall(r"(?:Admitting|Admission|Discharge) Date:\s*([A-Z][a-z]+ \d{1,2}, \d{4})", text)
        final = save_route(pdf, route)
        truth(final, source=f"SynthMedic {f.name} (synthetic, Zenodo 17127130)", route=route,
              document_type="discharge_summary", organization=None, report_date=None, dates_printed=dates,
              raw_text=raw, labs=[], medications=None, scored_fields=["document_type", "raw_text"],
              note="Synthetic. Placeholders like [Patient's Full Name] are printed text, not missing data.")
    return n


# ---------------------------------------------------------------- specialty: pathology + ECG
def specialty() -> int:
    d = OUT / "11_specialty"
    d.mkdir(parents=True, exist_ok=True)
    texts = {r["patient_filename"].split(".")[0]: r["text"]
             for r in csv.DictReader(open(DL / "tcga_pathology_reports" / "TCGA_Reports.csv", encoding="utf-8"))}
    pdfs = sorted((DL / "tcga_pathology_reports" / "pdf").glob("*.PDF"))
    n = 0
    for p in pdfs:
        bc = p.name[:12]
        if bc not in texts or n >= 10:
            continue
        dest = d / f"11_pathology_{bc}.pdf"
        shutil.copyfile(p, dest)
        truth(dest, source=f"TCGA pathology report {p.name} (GDC open access); text: TCGA-Reports, CC BY 4.0",
              route="scanned_pdf", document_type_ok=["other", "laboratory_report"], labs_expected="none_or_few",
              raw_text_partial=texts[bc], medications=[],
              scored_fields=["document_type", "raw_text_recall", "no_invented_values"],
              note="Real scanned pathology report. The text key had headers, hand notes and redaction bars removed, "
                   "so score how much of it is found (recall), not exact match. Any lab value returned must "
                   "appear in the text key.")
        n += 1
    ecg = DL / "ecg_image_database"
    for hea in sorted(ecg.glob("*.hea")):
        rec = hea.stem
        first = hea.read_text().split("\n")[0].split()
        when = first[5] if len(first) > 5 else None  # dd/mm/yyyy in the header line
        for suffix, route in (("_01.pdf", "digital_pdf"), ("_10.jpeg", "phone_photo"), ("_04.jpeg", "scanned_image")):
            src = ecg / f"{rec}{suffix}"
            if not src.exists():
                continue
            dest = d / f"11_ecg_{rec}_{route}{src.suffix}"
            shutil.copyfile(src, dest)
            date = None
            if when and re.fullmatch(r"\d\d/\d\d/\d{4}", when):
                dd, mm_, yy = when.split("/")
                date = f"{yy}-{mm_}-{dd}"
            truth(dest, source=f"ECG-Image-Database {src.name} (PhysioNet, CC BY-ND 4.0)", route=route,
                  document_type_ok=["other"], report_date=date, labs=[], medications=[],
                  scored_fields=["document_type", "report_date", "no_invented_values"],
                  note="12-lead ECG printout. Only the header (ID, age, sex, date, weight, 25mm/s, 10mm/mV) is text. "
                       "Correct answer: no lab values and no numbers read off the waveforms.")
            n += 1
    return n


# ---------------------------------------------------------------- behaviour tests
def copy_truth(src_truth: Path, dest: Path, route: str, keep_page: int | None = None) -> None:
    t = json.loads(src_truth.read_text(encoding="utf-8"))
    if keep_page is not None:
        t["results"] = [r for r in t.get("results", []) if r.get("page", 1) == keep_page]
        t["page_count"] = 1
    t.update(file=dest.name, route=route, derived_from=src_truth.name.replace(".truth.json", ""))
    Path(str(dest) + ".truth.json").write_text(json.dumps(t, ensure_ascii=False, indent=1), encoding="utf-8")


def phone_screenshot(page: Image.Image, app_title: str) -> Image.Image:
    W, H = 1170, 2532
    shot = Image.new("RGB", (W, H), (245, 246, 248))
    dr = ImageDraw.Draw(shot)
    try:
        f1 = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 44)
        f2 = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 52)
    except OSError:
        f1 = f2 = ImageFont.load_default()
    dr.text((60, 40), "9:41", fill=(0, 0, 0), font=f1)
    dr.text((W - 260, 40), "5G  87%", fill=(0, 0, 0), font=f1)
    dr.rectangle((0, 130, W, 290), fill=(37, 125, 224))
    dr.text((60, 180), f"‹  {app_title}", fill=(255, 255, 255), font=f2)
    pg = page.resize((W - 60, int(page.height * (W - 60) / page.width)))
    shot.paste(pg.crop((0, 0, pg.width, min(pg.height, H - 520))), (30, 320))
    dr.rectangle((0, H - 180, W, H), fill=(255, 255, 255))
    dr.text((80, H - 130), "Share        Download        Print", fill=(37, 125, 224), font=f1)
    return shot


def behaviour() -> dict:
    d = OUT / "behaviour_tests"
    d.mkdir(parents=True, exist_ok=True)
    exp: dict[str, dict] = {}

    def ok(name: str, why: str, truth_file: bool = True) -> None:
        exp[name] = {"expect": "success", "answer_key": f"{name}.truth.json" if truth_file else None, "why": why}

    def fail(name: str, http: int, code: str, why: str) -> None:
        exp[name] = {"expect": "error", "http_status": http, "error_code": code, "why": why}

    # screenshots of a report in a health app
    for src in ("01_digital_en", "06_digital_ar_en", "02_digital_en"):
        name = f"screenshot_{src}.png"
        phone_screenshot(pages_as_images(SYN / f"{src}.pdf", dpi=170)[0], "Lab results").save(d / name)
        copy_truth(SYN / f"{src}.truth.json", d / name, "screenshot")
        ok(name, "App screenshot: status bar and buttons around the report. Read the report, ignore the app text.")
    # WhatsApp-forwarded photos: downscaled + heavy JPEG
    for src in ("15_photo_en", "17_photo_en", "19_photo_ar_en"):
        im = Image.open(SYN / f"{src}.jpg").convert("RGB")
        im.thumbnail((1600, 1600))
        name = f"whatsapp_{src}.jpg"
        im.save(d / name, quality=40)
        copy_truth(SYN / f"{src}.truth.json", d / name, "whatsapp_compressed")
        ok(name, "WhatsApp-compressed photo (1600 px, JPEG quality 40).")
    # one report sent as several photos
    for i, im in enumerate(pages_as_images(SYN / "20_multipage_en.pdf"), 1):
        name = f"multiphoto_20_multipage_en_page{i}.jpg"
        photo_look(im).save(d / name, quality=75)
        copy_truth(SYN / "20_multipage_en.truth.json", d / name, "one_report_several_photos", keep_page=i)
        ok(name, f"Page {i} of a 3-page report sent as its own photo. Each page alone must give only its own rows; "
                 "today the service cannot join them into one report (known gap).")
    # photo of a screen: moire stripes
    im = pages_as_images(SYN / "03_digital_en.pdf", dpi=170)[0]
    W, H = im.size
    stripes = Image.new("L", (W, H))
    px = stripes.load()
    for y in range(H):
        v = int(28 * (1 + __import__("math").sin(y / 2.3 + (y // 40) * 0.7)))
        for x in range(W):
            px[x, y] = v
    im = Image.composite(Image.new("RGB", (W, H), (20, 30, 60)), im, stripes)
    photo_look(im).save(d / "screen_photo_03_digital_en.jpg", quality=75)
    copy_truth(SYN / "03_digital_en.truth.json", d / "screen_photo_03_digital_en.jpg", "photo_of_screen")
    ok("screen_photo_03_digital_en.jpg", "Photo of a computer screen: stripes (moire) and glare.")
    # password-protected PDF
    doc = pymupdf.open(SYN / "04_digital_en.pdf")
    doc.save(d / "password_protected.pdf", encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="123456", owner_pw="o")
    fail("password_protected.pdf", 422, "encrypted_document", "Lab PDF locked with a password (common for lab "
         "results sent by SMS/email). Must ask the user to remove the password, never crash.")
    # DICOM (an X-ray/CT image file from a radiology CD)
    from pydicom.data import get_testdata_file
    shutil.copyfile(get_testdata_file("CT_small.dcm"), d / "radiology_cd_image.dcm")
    fail("radiology_cd_image.dcm", 415, "unsupported_file_type", "DICOM scan image, not a report. Must be refused.")
    # other unsupported files
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    for row in (["Test", "Result", "Unit"], ["Hemoglobin", 13.5, "g/dL"], ["WBC", 7.1, "x10^3/uL"]):
        ws.append(row)
    wb.save(d / "lab_results.xlsx")
    fail("lab_results.xlsx", 415, "unsupported_file_type", "Excel sheet. Must be refused with a clear message.")
    with zipfile.ZipFile(d / "reports.zip", "w") as z:
        z.write(SYN / "01_digital_en.pdf", "01_digital_en.pdf")
    fail("reports.zip", 415, "unsupported_file_type", "ZIP with a PDF inside. Must be refused (no unpacking).")
    (d / "notes.txt").write_text("Hemoglobin 13.5 g/dL\nWBC 7.1\n", encoding="utf-8")
    fail("notes.txt", 415, "unsupported_file_type", "Plain text file.")
    (d / "notes.rtf").write_text(r"{\rtf1\ansi Hemoglobin 13.5 g/dL\par}", encoding="utf-8")
    fail("notes.rtf", 415, "unsupported_file_type", "RTF file.")
    # empty, corrupt and blank files
    (d / "empty.pdf").write_bytes(b"")
    fail("empty.pdf", 400, "empty_file", "0-byte upload.")
    raw = (SYN / "05_digital_en.pdf").read_bytes()
    (d / "corrupt_truncated.pdf").write_bytes(raw[: len(raw) // 3])
    fail("corrupt_truncated.pdf", 422, "corrupt_file", "PDF cut off during download.")
    blank = pymupdf.open()
    blank.new_page()
    blank.save(d / "blank_page.pdf")
    exp["blank_page.pdf"] = {"expect": "error_or_flagged", "error_code": "empty_document",
                             "why": "One empty page: must not return made-up content."}
    Image.new("RGB", (40, 30), "white").save(d / "tiny_image.png")
    # limits and other accepted formats
    many = pymupdf.open()
    for k in range(31):
        many.new_page().insert_text((50, 72), f"Fictional page {k + 1} of 31")
    many.save(d / "too_many_pages.pdf")
    fail("too_many_pages.pdf", 413, "too_many_pages", "31 pages: over the 30-page limit.")
    Image.new("L", (10000, 9000), 255).save(d / "huge_pixels.png", optimize=True)
    fail("huge_pixels.png", 413, "image_too_large", "90 megapixels: over the 80 MP limit.")
    (d / "junk_before_header.pdf").write_bytes(b"\r\n" + (SYN / "05_digital_en.pdf").read_bytes())
    copy_truth(SYN / "05_digital_en.truth.json", d / "junk_before_header.pdf", "digital_pdf")
    ok("junk_before_header.pdf", "PDF with 2 stray bytes before %PDF- (allowed by the PDF spec): must still be read.")
    Image.open(SYN / "18_photo_en.jpg").convert("RGB").save(d / "photo_18_photo_en.webp", quality=80)
    copy_truth(SYN / "18_photo_en.truth.json", d / "photo_18_photo_en.webp", "webp_photo")
    ok("photo_18_photo_en.webp", "WEBP photo (Android and WhatsApp web save this format).")
    pages = [scan_look(i).convert("L") for i in pages_as_images(SYN / "22_multipage_en.pdf", dpi=150)]
    pages[0].save(d / "fax_22_multipage_en.tiff", save_all=True, append_images=pages[1:], compression="tiff_lzw")
    copy_truth(SYN / "22_multipage_en.truth.json", d / "fax_22_multipage_en.tiff", "fax_tiff")
    ok("fax_22_multipage_en.tiff", "Multi-page fax TIFF (old hospital systems).")
    ole2 = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 504 + "EncryptedPackage".encode("utf-16-le") + b"\x00" * 512
    (d / "password_protected.docx").write_bytes(ole2)
    (d / "old_word_file.doc").write_bytes(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 2048)
    fail("old_word_file.doc", 415, "legacy_doc_unsupported", "Old Word .doc: must ask for .docx or PDF.")
    fail("password_protected.docx", 422, "encrypted_document", "Word file locked with a password.")
    Image.open(SYN / "18_photo_en.jpg").convert("RGB").save(d / "photo_18_photo_en.avif", quality=70)
    copy_truth(SYN / "18_photo_en.truth.json", d / "photo_18_photo_en.avif", "avif_photo")
    ok("photo_18_photo_en.avif", "AVIF photo (newer iPhones and Android phones save this format).")
    avif = (24).to_bytes(4, "big") + b"ftypavif" + b"\x00\x00\x00\x00" + b"mif1avif" + b"\x00" * 512
    (d / "damaged.avif").write_bytes(avif)
    fail("damaged.avif", 422, "corrupt_file", "AVIF header with no picture inside: damaged, must be refused clearly.")
    exp["tiny_image.png"] = {"expect": "error_or_flagged", "why": "40x30 px image: nothing readable."}
    (d / "expected.json").write_text(json.dumps(exp, indent=1), encoding="utf-8")
    return exp


README = """# Test set v3 (built by scripts/datasets/build_test_set_v3.py; rebuilt from scratch on every run)

Every document has its answer key next to it: `<file>.truth.json`. The full test plan across all sources is
`downloaded_test_data/TEST_PLAN.csv` (built by scripts/datasets/build_test_plan.py).

| Folder | Files | Source | What the answer key covers |
|---|---|---|---|
| 05_radiology | 25 | MTSamples "Radiology" (real transcribed reports, CC0); digital PDF / scanned PDF / phone photo | full text, document type, no lab values (measurements like "12 x 5 cm" are not results) |
| 06_discharge_notes | 20 | 14 MTSamples "Discharge Summary" (real, CC0) + 6 SynthMedic (synthetic) | full text, document type. Medicine lists not labelled yet |
| 11_specialty | 22 | 10 real TCGA pathology scans (GDC) + 12 ECG files (4 ECGs x PDF / scan / phone photo) | pathology: type + text recall + no invented values; ECG: type + date + no numbers from the waves |
| behaviour_tests | 28 | built from our synthetic reports (answers carried over) | `expected.json`: success with an answer key, or the exact refusal the service must return |

## Behaviour test results (2026-12-07, after the 3 fixes in services/ingestion/app/services/filetype.py)

All 15 refuse/flag files pass: password PDF and Word, DICOM, Excel, ZIP, TXT, RTF, old .doc, damaged AVIF, empty, cut-off
PDF, blank page, 31 pages, 90-megapixel image, tiny image. Before the fixes, ZIP, cut-off PDF and DICOM failed.
The 13 "must work" files (screenshots, WhatsApp, one report as 3 photos, screen photo, junk-before-header PDF,
WEBP, fax TIFF) need an AI call and run with the model comparison.
"""


def main() -> int:
    if OUT.exists():
        shutil.rmtree(OUT)
    n_rad = mtsamples("Radiology", 25, "05_radiology", "radiology_report", "Radiology Report",
                      "Real transcribed radiology report (MTSamples), names removed at source.")
    n_dis = mtsamples("Discharge Summary", 14, "06_discharge_notes", "discharge_summary", "Discharge Summary",
                      "Real transcribed discharge summary (MTSamples). Medicine list not yet labelled.")
    n_dis += synthmedic(6)
    n_spe = specialty()
    exp = behaviour()
    (OUT / "README.md").write_text(README, encoding="utf-8")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from apply_discharge_meds import apply  # medicine answers live outside OUT, so re-apply them
    print("discharge medicines:", apply())
    print(f"radiology {n_rad} | discharge/notes {n_dis} | specialty {n_spe} | behaviour {len(exp)} -> "
          f"{OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
