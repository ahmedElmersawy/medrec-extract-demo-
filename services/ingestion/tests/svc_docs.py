"""In-memory test documents (all fictional). Nothing here touches disk."""

from __future__ import annotations

import io
import random

import pymupdf
from docx import Document
from PIL import Image
from pillow_heif import register_heif_opener

register_heif_opener()

LAB_TEXT = ("Fictional Lab (synthetic)\nReport date: 2026-03-04\n"
            "Hemoglobin 13.5 g/dL 13.0 - 17.0\nWBC 13.8 H x10^9/L 4.0 - 11.0\nCRP <0.5 mg/L < 5\n")


def pdf(pages: list[str | None]) -> bytes:
    """One page per entry: a string -> a text page; None -> an image-only ('scanned') page."""
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page(width=595, height=842)
        if text is None:
            page.insert_image(pymupdf.Rect(40, 40, 555, 400), stream=image("png", size=(600, 400)))
        else:
            page.insert_text((50, 72), text, fontsize=11)
    return doc.tobytes(no_new_id=True)


def encrypted_pdf() -> bytes:
    doc = pymupdf.open()
    doc.new_page().insert_text((50, 72), "secret")
    return doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="u", owner_pw="o")


def image(fmt: str, size: tuple[int, int] = (400, 300), noise: bool = False) -> bytes:
    if noise:
        rnd = random.Random(0)
        im = Image.frombytes("RGB", size, bytes(rnd.getrandbits(8) for _ in range(size[0] * size[1] * 3)))
    else:
        im = Image.new("RGB", size, "white")
    buf = io.BytesIO()
    im.save(buf, format={"jpeg": "JPEG", "png": "PNG", "webp": "WEBP", "heif": "HEIF"}[fmt])
    return buf.getvalue()


def tiff(n_pages: int) -> bytes:
    frames = [Image.new("RGB", (200, 100), c) for c in ("white", "gray", "black")[:n_pages]] or []
    frames += [Image.new("RGB", (200, 100), "white") for _ in range(n_pages - len(frames))]
    buf = io.BytesIO()
    frames[0].save(buf, format="TIFF", save_all=True, append_images=frames[1:])
    return buf.getvalue()


def docx(arabic: bool = True) -> bytes:
    d = Document()
    d.add_paragraph("Fictional Clinic (synthetic) - Lab results")
    t = d.add_table(rows=2, cols=3)
    for i, cells in enumerate([("Test", "Result", "Unit"), ("Hemoglobin", "13.5", "g/dL")]):
        for j, v in enumerate(cells):
            t.cell(i, j).text = v
    if arabic:
        d.add_paragraph("الهيموجلوبين ١٣٫٥")
    d.add_paragraph("End of report")
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def legacy_doc() -> bytes:
    return b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 1024


def encrypted_docx() -> bytes:
    return b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 512 + "EncryptedPackage".encode("utf-16-le") + b"\x00" * 64


def xlsx_like_zip() -> bytes:
    import zipfile

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("xl/workbook.xml", "<workbook/>")
    return buf.getvalue()
