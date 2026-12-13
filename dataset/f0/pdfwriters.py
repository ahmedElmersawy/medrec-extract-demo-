"""PyMuPDF writers for Arabic PDFs with controlled text layers (clean, presentation-form, word-order reversed)."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import pymupdf

FONTS = Path(__file__).resolve().parents[1] / "fonts"
AR_FONT = FONTS / "NotoSansArabic.ttf"
_AR = re.compile(r"[\u0600-\u06FF]")


def logical_cmap(stream: bytes) -> bytes:
    """Rewrite a ToUnicode CMap so shaped Arabic glyphs map to base letters (NFKC), as a correct
    PDF producer writes it. Used to build a *clean* Arabic text layer: every PyMuPDF writer
    otherwise stores presentation forms (itself a real-world broken-layer case)."""
    txt = stream.decode("latin-1")
    mapping: dict[int, str] = {}
    for block in re.findall(r"beginbfrange(.*?)endbfrange", txt, re.DOTALL):
        for a, b, c in re.findall(r"<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>", block):
            for i in range(int(b, 16) - int(a, 16) + 1):
                mapping[int(a, 16) + i] = chr(int(c, 16) + i)
    for block in re.findall(r"beginbfchar(.*?)endbfchar", txt, re.DOTALL):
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



def fix_cmaps(doc: pymupdf.Document) -> pymupdf.Document:
    """Return a copy whose ToUnicode CMaps map shaped glyphs to base letters (a clean logical layer)."""
    doc = pymupdf.open(stream=doc.tobytes(), filetype="pdf")
    for xref in range(1, doc.xref_length()):
        if doc.xref_is_stream(xref) and b"beginbf" in (doc.xref_stream(xref) or b""):
            doc.update_stream(xref, logical_cmap(doc.xref_stream(xref)))
    return doc


def write_rtl_lines(page: pymupdf.Page, lines: list[str], *, top: float = 72, size: float = 11, gap: float = 6,
                    right: float | None = None) -> None:
    """Right-aligned RTL lines placed TOKEN BY TOKEN from the right edge (visually correct Arabic rows).
    Extractors read the tokens left-to-right, so the text layer comes out in visual (reversed) WORD order;
    Arabic tokens are shaped with right_to_left=1, Latin/number tokens left-to-right."""
    font = pymupdf.Font(fontfile=str(AR_FONT))
    latin = pymupdf.Font("helv")
    right = right or page.rect.width - 50
    tw = pymupdf.TextWriter(page.rect)
    y = top
    for line in lines:
        x = right
        for tok in re.split(r"\s{2,}|(?<=\S) (?=\S)", line):
            if not tok:
                continue
            f = font if _AR.search(tok) else latin
            w = f.text_length(tok, fontsize=size)
            tw.append((x - w, y), tok, font=f, fontsize=size, right_to_left=1 if _AR.search(tok) else 0)
            x -= w + size * 0.45
        y += size + gap
    tw.write_text(page)
