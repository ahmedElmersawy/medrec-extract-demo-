"""DOCX -> text in reading order, in memory.

Order: page headers, then the body (paragraphs, tables incl. nested tables, text boxes), then
footers. Text is kept in logical (stored) order: Word stores Arabic logically and RTL is only a
display property, so no reordering is needed. Table rows are joined cell by cell with " | " in
stored cell order, which for RTL (bidiVisual) tables is right-to-left, matching how the header
row reads. Embedded raster images are returned too, for documents that are scans pasted into Word.
"""

from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass, field

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from PIL import Image

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
MC_NS = "http://schemas.openxmlformats.org/markup-compatibility/2006"
_TEXTBOX_XPATH = f".//{{{W_NS}}}txbxContent"
MIN_IMAGE_SIDE = 300  # logos/signatures are skipped; a pasted page scan is far larger


@dataclass
class DocxContent:
    text: str
    images: list[bytes] = field(default_factory=list)


def _cell_text(cell) -> str:  # noqa: ANN001
    parts: list[str] = []
    for block in cell.iter_inner_content():
        if isinstance(block, Paragraph):
            if block.text.strip():
                parts.append(block.text.strip())
        elif isinstance(block, Table):  # nested table: flatten into the cell
            parts.extend(_table_lines(block))
    return " ".join(parts)


def _table_lines(table: Table) -> list[str]:
    lines = []
    for row in table.rows:
        cells: list[str] = []
        prev = None
        for cell in row.cells:
            if cell._tc is prev:  # horizontally merged cell: python-docx repeats it
                continue
            prev = cell._tc
            cells.append(_cell_text(cell))
        if any(cells):
            lines.append(" | ".join(cells))
    return lines


def _textbox_lines(paragraph: Paragraph) -> list[str]:
    lines = []
    for box in paragraph._p.iterfind(_TEXTBOX_XPATH):
        # Skip the VML fallback copy of the same box (mc:Fallback), which would duplicate text.
        anc, fallback = box.getparent(), False
        while anc is not None:
            if anc.tag == f"{{{MC_NS}}}Fallback":
                fallback = True
                break
            anc = anc.getparent()
        if fallback:
            continue
        for p in box.iter(f"{{{W_NS}}}p"):
            t = "".join(x.text or "" for x in p.iter(f"{{{W_NS}}}t")).strip()
            if t:
                lines.append(t)
    return lines


def _blocks(container) -> list[str]:  # noqa: ANN001 (Document body, header or footer)
    lines: list[str] = []
    for block in container.iter_inner_content():
        if isinstance(block, Paragraph):
            if block.text.strip():
                lines.append(block.text.strip())
            lines.extend(_textbox_lines(block))
        elif isinstance(block, Table):
            lines.extend(_table_lines(block))
    return lines


def _images(data: bytes) -> list[bytes]:
    out = []
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for name in sorted(n for n in z.namelist() if n.startswith("word/media/")):
            blob = z.read(name)
            try:
                with Image.open(io.BytesIO(blob)) as im:
                    if min(im.size) >= MIN_IMAGE_SIDE:
                        out.append(blob)
            except Exception:  # EMF/WMF and other vector formats: not page scans
                continue
    return out


def read_docx(data: bytes) -> DocxContent:
    doc = Document(io.BytesIO(data))
    head: list[str] = []
    foot: list[str] = []
    for section in doc.sections:
        for hf, sink in ((section.header, head), (section.footer, foot)):
            if not hf.is_linked_to_previous:
                for line in _blocks(hf):
                    if line not in sink:
                        sink.append(line)
    lines = head + _blocks(doc) + foot
    return DocxContent(text="\n".join(lines), images=_images(data))
