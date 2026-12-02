"""In-memory PDF fixtures for text-layer and router tests (fictional content only).

Each page spec is one of:
  ("text", lines, "en"|"ar")   native text page
  ("scan",)                    image-only page (no text layer)
  ("ocr_scan", lines)          page-sized image with an invisible OCR text layer on top
  ("blank",)                   empty page
  ("ar_shaped", lines)         Arabic stored as presentation-form glyphs (what PyMuPDF writers emit)

Clean Arabic pages are written in logical order, then the font's ToUnicode CMap is rewritten to
base letters (NFKC), which is what a correct PDF producer writes.
"""

from __future__ import annotations

import io
import re
import unicodedata

import pymupdf
from PIL import Image, ImageDraw

from medrec import REPO_ROOT

AR_FONT = REPO_ROOT / "dataset" / "fonts" / "NotoSansArabic.ttf"

EN_LINES = [
    "Fictional Lab (synthetic) - LABORATORY REPORT",
    "Patient: Test Patient   MRN: SYN-000001",
    "Test            Result   Unit      Reference range",
    "Hemoglobin      13.5     g/dL      13.0 - 17.0",
    "WBC             13.8 H   x10^9/L   4.0 - 11.0",
    "CRP             <0.5     mg/L      < 5",
    "Report date: 2026-03-04",
]
AR_LINES = [
    "تقرير المختبر التجريبي",
    "اسم المريض: مريض تجريبي",
    "التحليل النتيجة الوحدة المعدل الطبيعي",
    "الهيموجلوبين 13.5 g/dL 13.0 - 17.0",
    "كريات الدم البيضاء 6.1",
    "الصفائح الدموية 250",
    "السكر الصائم 92 mg/dL",
    "ملاحظة: العينة سليمة والنتيجة نهائية",
    "التاريخ 2026/03/04",
]


def reversed_lines(lines: list[str]) -> list[str]:
    """Visual-order text layer: each line stored right-to-left (digits reversed too)."""
    return [line[::-1] for line in lines]


def fragmented_lines(lines: list[str]) -> list[str]:
    """Chromium-style broken layer: Arabic words split into single letters."""
    return [" ".join(ch for ch in line if not ch.isspace()) for line in lines]


def _isolated_forms() -> dict[str, str]:
    out: dict[str, str] = {}
    for cp in range(0xFE70, 0xFEFD):
        d = unicodedata.decomposition(chr(cp))
        if d.startswith("<isolated>"):
            out.setdefault(chr(int(d.split()[1], 16)), chr(cp))
    return out


def presentation_form_lines(lines: list[str]) -> list[str]:
    forms = _isolated_forms()
    return ["".join(forms.get(c, c) for c in line) for line in lines]


def with_arabic_indic_digits(lines: list[str]) -> list[str]:
    table = str.maketrans("0123456789.", "٠١٢٣٤٥٦٧٨٩٫")
    return [line.translate(table) for line in lines]


def _logical_cmap(stream: bytes) -> bytes:
    """Rewrite a ToUnicode CMap so shaped Arabic glyphs map to base letters (NFKC), as a correct
    PDF producer writes it. Used to build a *clean* Arabic text layer: every PyMuPDF writer
    otherwise stores presentation forms (itself a real-world broken-layer case)."""
    txt = stream.decode("latin-1")
    mapping: dict[int, str] = {}
    for block in re.findall(r"beginbfrange(.*?)endbfrange", txt, re.S):
        for a, b, c in re.findall(r"<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>", block):
            for i in range(int(b, 16) - int(a, 16) + 1):
                mapping[int(a, 16) + i] = chr(int(c, 16) + i)
    for block in re.findall(r"beginbfchar(.*?)endbfchar", txt, re.S):
        for a, c in re.findall(r"<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>", block):
            mapping[int(a, 16)] = bytes.fromhex(c).decode("utf-16-be", errors="replace")
    head = txt[: min(i for i in (txt.find("beginbfrange"), txt.find("beginbfchar")) if i >= 0)]
    head = head[: head.rfind("\n") + 1]
    items = sorted(mapping.items())
    body = []
    for i in range(0, len(items), 100):
        chunk = items[i:i + 100]
        body.append(f"{len(chunk)} beginbfchar")
        body += [f"<{code:04x}> <{unicodedata.normalize('NFKC', dst).encode('utf-16-be').hex()}>" for code, dst in chunk]
        body.append("endbfchar")
    return (head + "\n".join(body) + "\nendcmap\nCMapName currentdict /CMap defineresource pop\nend\nend\n").encode()


def _arabic_page(page: pymupdf.Page, lines: list[str]) -> None:
    font = pymupdf.Font(fontfile=str(AR_FONT))
    tw = pymupdf.TextWriter(page.rect)
    for i, line in enumerate(lines):
        tw.append((50, 72 + 16 * i), line, font=font, fontsize=11, right_to_left=1)  # logical order
    tw.write_text(page)


def _scan_png(w: int = 1240, h: int = 1754) -> bytes:
    im = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(im)
    for i in range(12):
        d.rectangle([120, 200 + i * 90, 1100, 230 + i * 90], fill=(40, 40, 40))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def build_pdf(pages: list[tuple]) -> bytes:
    doc = pymupdf.open()
    for spec in pages:
        page = doc.new_page(width=595, height=842)
        kind = spec[0]
        if kind == "text":
            _, lines, script = spec
            if script == "ar":
                _arabic_page(page, lines)
            else:
                page.insert_text((50, 72), "\n".join(lines), fontsize=11, fontname="helv")
        elif kind == "scan":
            page.insert_image(page.rect, stream=_scan_png())
        elif kind == "ocr_scan":
            page.insert_image(page.rect, stream=_scan_png())
            page.insert_text((50, 72), "\n".join(spec[1]), fontsize=11, fontname="helv", render_mode=3)  # invisible
        elif kind == "ar_shaped":  # Arabic stored as presentation-form glyphs (no CMap fix)
            _arabic_page(page, spec[1])
        elif kind != "blank":
            raise ValueError(kind)
    kinds = {(sp[0], sp[2] if sp[0] == "text" else None) for sp in pages}
    if ("ar_shaped", None) in kinds and ("text", "ar") in kinds:
        raise ValueError("'ar_shaped' and clean Arabic pages share one font: put them in separate PDFs")
    doc = pymupdf.open(stream=doc.tobytes(), filetype="pdf")
    clean_ar = any(spec[0] == "text" and spec[2] == "ar" for spec in pages)
    if clean_ar:
        for xref in range(1, doc.xref_length()):
            if doc.xref_is_stream(xref) and b"beginbf" in (doc.xref_stream(xref) or b""):
                doc.update_stream(xref, _logical_cmap(doc.xref_stream(xref)))
    return doc.tobytes(no_new_id=True)
