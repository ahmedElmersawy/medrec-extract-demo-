"""DOCX -> text: paragraphs and tables in body (reading) order. In memory only."""

from __future__ import annotations

import io

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph


def _table_lines(table: Table) -> list[str]:
    lines = []
    for row in table.rows:
        cells: list[str] = []
        for cell in row.cells:
            t = " ".join(p.text.strip() for p in cell.paragraphs if p.text.strip())
            if not cells or cells[-1] != t:  # merged cells repeat; keep one copy
                cells.append(t)
        if any(cells):
            lines.append(" | ".join(cells))
    return lines


def read_docx(data: bytes) -> str:
    doc = Document(io.BytesIO(data))
    lines: list[str] = []
    for block in doc.iter_inner_content():
        if isinstance(block, Paragraph):
            if block.text.strip():
                lines.append(block.text.strip())
        elif isinstance(block, Table):
            lines.extend(_table_lines(block))
    return "\n".join(lines)
