"""DOCX reader: reading order, table cells (merged + nested), text boxes, headers/footers, Arabic RTL,
pictures-only documents."""

from __future__ import annotations

import io

import svc_docs as d
from docx import Document
from docx.oxml import parse_xml
from docx.oxml.ns import qn
from svc_helpers import upload

from app.services.docx_reader import read_docx

TEXTBOX_XML = (
    '<w:r xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
    'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
    'xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" '
    'xmlns:v="urn:schemas-microsoft-com:vml">'
    '<mc:AlternateContent><mc:Choice Requires="wps"><w:drawing><wps:txbx><w:txbxContent>'
    '<w:p><w:r><w:t>Box: Fictional Lab stamp</w:t></w:r></w:p>'
    '</w:txbxContent></wps:txbx></w:drawing></mc:Choice>'
    '<mc:Fallback><w:pict><v:shape><v:textbox><w:txbxContent>'
    '<w:p><w:r><w:t>Box: Fictional Lab stamp</w:t></w:r></w:p>'
    '</w:txbxContent></v:textbox></v:shape></w:pict></mc:Fallback></mc:AlternateContent></w:r>'
)


def rich_docx() -> bytes:
    doc = Document()
    doc.sections[0].header.paragraphs[0].text = "HEADER Fictional Lab (synthetic)"
    doc.sections[0].footer.paragraphs[0].text = "FOOTER page 1"
    doc.add_paragraph("Intro line")
    rtl = doc.add_paragraph("الهيموجلوبين ١٣٫٥ g/dL")
    rtl.paragraph_format.element.get_or_add_pPr().append(parse_xml(
        '<w:bidi xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/>'))
    t = doc.add_table(rows=2, cols=3)
    t.cell(0, 0).merge(t.cell(0, 1)).text = "Merged header"
    t.cell(0, 2).text = "Unit"
    t.cell(1, 0).text = "WBC"
    t.cell(1, 1).text = "6.1"
    inner = t.cell(1, 2).add_table(rows=1, cols=2)
    inner.cell(0, 0).text = "x10^9/L"
    inner.cell(0, 1).text = "nested"
    p = doc.add_paragraph("Before box")
    p._p.append(parse_xml(TEXTBOX_XML))
    doc.add_paragraph("Last body line")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_reading_order_and_structure():
    lines = read_docx(rich_docx()).text.splitlines()
    assert lines[0] == "HEADER Fictional Lab (synthetic)"
    assert lines[-1] == "FOOTER page 1"
    i = lines.index
    assert i("Intro line") < i("الهيموجلوبين ١٣٫٥ g/dL") < i("Merged header | Unit") < i("Before box") \
        < i("Box: Fictional Lab stamp") < i("Last body line")
    assert "WBC | 6.1 | x10^9/L | nested" in lines  # nested table flattened inside its cell
    assert lines.count("Box: Fictional Lab stamp") == 1  # VML fallback copy not duplicated


def test_arabic_rtl_paragraph_is_logical_order():
    text = read_docx(rich_docx()).text
    assert "الهيموجلوبين ١٣٫٥" in text  # stored order, no reversal
    assert qn("w:bidi")  # (namespace helper sanity)


def _picture_docx(with_text: bool) -> bytes:
    doc = Document()
    if with_text:
        doc.add_paragraph("Fictional report with a pasted scan")
    doc.add_picture(io.BytesIO(d.image("png", size=(800, 1100))))
    doc.add_picture(io.BytesIO(d.image("png", size=(80, 40))))  # small logo: ignored
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_pictures_only_docx_goes_to_vision(client):
    assert len(read_docx(_picture_docx(False)).images) == 1
    body = upload(client, _picture_docx(False)).json()
    assert [(r["branch"], r["reason"]) for r in body["routes"]] == [("vision", "docx_images_only")]
    assert body["extraction_method"] == "vision_llm"


def test_text_plus_picture_is_flagged(client):
    body = upload(client, _picture_docx(True)).json()
    assert body["routes"][0]["branch"] == "docx_text"
    assert "docx_embedded_images_not_read" in body["review_reasons"]


def test_empty_docx_is_422(client):
    buf = io.BytesIO()
    Document().save(buf)
    r = upload(client, buf.getvalue())
    assert r.status_code == 422 and r.json()["error_code"] == "empty_document"
