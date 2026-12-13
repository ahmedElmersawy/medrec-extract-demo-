"""Word documents in the FWG house style (see firm_style.py).

A document is a list of blocks:
    ("title", text) ("subtitle", text) ("h1"|"h2"|"h3", text) ("p", runs) ("bullet", runs, level)
    ("number", runs, level) ("table", rows) ("code", text) ("note", runs)
runs = list of (text, bold, italic); a plain string is accepted too, with **bold** and *italic* marks.

    blocks = from_docx(path) | from_markdown(text)      (read)
    write_docx(blocks, path, footer_title)               (write, house style)
"""

from __future__ import annotations

import copy
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from firm_style import (BODY_CS, BODY_FONT, BODY_PT, FIRM, H1_PT, H2_PT, H3_PT, HEAD_CS, HEAD_FONT, SMALL_PT,
                        TITLE_PT)

Runs = list[tuple[str, bool, bool]]
_MARK = re.compile(r"(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|`[^`]+`)")
_LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


def runs_of(x: str | Runs) -> Runs:
    """'**Bold** and *italic*' -> runs. Markdown links keep their text; code marks are dropped."""
    if not isinstance(x, str):
        return x
    x = _LINK.sub(r"\1", x)
    out: Runs = []
    for part in _MARK.split(x):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            out.append((part[2:-2], True, False))
        elif part.startswith("`") and part.endswith("`"):
            out.append((part[1:-1], False, False))
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            out.append((part[1:-1], False, True))
        else:
            out.append((part, False, False))
    return out


# ------------------------------------------------------------------------------------------------ writing

def _fonts(rpr, head: bool) -> None:
    """Theme fonts, so Word shows 'Aptos (Body)', 'Arial (Body CS)', 'Aptos Display (Headings)',
    'Times New Roman (Headings CS)'."""
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for a in list(rf.attrib):
        del rf.attrib[a]
    m = "major" if head else "minor"
    rf.set(qn("w:asciiTheme"), f"{m}HAnsi")
    rf.set(qn("w:hAnsiTheme"), f"{m}HAnsi")
    rf.set(qn("w:eastAsiaTheme"), f"{m}EastAsia")
    rf.set(qn("w:cstheme"), f"{m}Bidi")


def _theme(doc) -> None:  # noqa: ANN001
    """Set the theme font scheme to the Office standard: Aptos / Aptos Display, CS Arial / Times New Roman."""
    for rel in doc.part.rels.values():
        if rel.reltype.endswith("/theme"):
            part = rel.target_part
            xml = part.blob.decode("utf-8")
            def font(block: str, latin: str, cs: str) -> str:
                b = re.sub(r'<a:latin typeface="[^"]*"', f'<a:latin typeface="{latin}"', block, count=1)
                return re.sub(r'<a:cs typeface="[^"]*"', f'<a:cs typeface="{cs}"', b, count=1)
            xml = re.sub(r"<a:majorFont>.*?</a:majorFont>",
                         lambda m: font(m.group(0), HEAD_FONT, HEAD_CS), xml, flags=re.S)
            xml = re.sub(r"<a:minorFont>.*?</a:minorFont>",
                         lambda m: font(m.group(0), BODY_FONT, BODY_CS), xml, flags=re.S)
            part._blob = xml.encode("utf-8")  # noqa: SLF001


def _style(doc, name: str, size: float, bold: bool, head: bool, before: float, after: float,  # noqa: ANN001
           keep_next: bool = False) -> None:
    st = doc.styles[name]
    f = st.font
    f.size, f.bold, f.italic = Pt(size), bold, False
    f.color.rgb = RGBColor(0, 0, 0)
    rpr = st.element.get_or_add_rPr()
    for tag in ("w:color",):
        for el in rpr.findall(qn(tag)):
            for a in list(el.attrib):
                if a != qn("w:val"):
                    del el.attrib[a]
    szcs = rpr.find(qn("w:szCs"))
    if szcs is None:
        szcs = OxmlElement("w:szCs")
        rpr.append(szcs)
    szcs.set(qn("w:val"), str(int(size * 2)))
    _fonts(rpr, head)
    pf = st.paragraph_format
    pf.space_before, pf.space_after = Pt(before), Pt(after)
    pf.line_spacing = 1.15
    pf.keep_with_next = keep_next
    ppr = st.element.get_or_add_pPr()
    for el in ppr.findall(qn("w:pBdr")):  # the Title style has a coloured bottom border in some templates
        ppr.remove(el)


def _setup(doc, landscape: bool) -> None:  # noqa: ANN001
    _theme(doc)
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    if landscape:
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width, sec.page_height = Inches(11), Inches(8.5)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, side, Inches(1))
    sec.header_distance = sec.footer_distance = Inches(0.5)
    _style(doc, "Normal", BODY_PT, False, False, 0, 6)
    _style(doc, "Title", TITLE_PT, True, True, 0, 4)
    _style(doc, "Subtitle", BODY_PT, False, False, 0, 14)
    _style(doc, "Heading 1", H1_PT, True, True, 16, 6, True)
    _style(doc, "Heading 2", H2_PT, True, True, 12, 4, True)
    _style(doc, "Heading 3", H3_PT, True, True, 10, 3, True)
    for name in ("List Bullet", "List Bullet 2", "List Bullet 3", "List Number", "List Number 2"):
        _style(doc, name, BODY_PT, False, False, 0, 3)
    for name in ("Subtitle", "Title"):
        rpr = doc.styles[name].element.get_or_add_rPr()
        for el in rpr.findall(qn("w:spacing")):
            rpr.remove(el)
    if "Hyperlink" in [s.name for s in doc.styles]:
        doc.styles["Hyperlink"].font.color.rgb = RGBColor(0, 0, 0)


def _footer(doc, title: str) -> None:  # noqa: ANN001
    p = doc.sections[0].footer.paragraphs[0]
    ppr = p._p.get_or_add_pPr()  # noqa: SLF001
    bdr = OxmlElement("w:pBdr")
    top = OxmlElement("w:top")
    for k, v in (("val", "single"), ("sz", "4"), ("space", "4"), ("color", "000000")):
        top.set(qn(f"w:{k}"), v)
    bdr.append(top)
    ppr.append(bdr)
    tabs = OxmlElement("w:tabs")
    sec = doc.sections[0]
    right = int((sec.page_width - sec.left_margin - sec.right_margin) / 635)  # EMU -> twips
    for pos in sorted({4320, 4680, 8640, 9360} - {right}):  # the built-in Footer style's tabs would catch the "\t"
        clr = OxmlElement("w:tab")
        clr.set(qn("w:val"), "clear")
        clr.set(qn("w:pos"), str(pos))
        tabs.append(clr)
    tab = OxmlElement("w:tab")
    tab.set(qn("w:val"), "right")
    tab.set(qn("w:pos"), str(right))
    tabs.append(tab)
    ppr.append(tabs)

    def run(text: str | None = None, field: str | None = None) -> None:
        r = p.add_run(text or "")
        r.font.size = Pt(SMALL_PT)
        r.font.color.rgb = RGBColor(0, 0, 0)
        _fonts(r._r.get_or_add_rPr(), False)  # noqa: SLF001
        if field:
            for kind, instr in (("begin", None), (None, field), ("separate", None), ("end", None)):
                if kind:
                    fc = OxmlElement("w:fldChar")
                    fc.set(qn("w:fldCharType"), kind)
                    r._r.append(fc)  # noqa: SLF001
                else:
                    it = OxmlElement("w:instrText")
                    it.set(qn("xml:space"), "preserve")
                    it.text = f" {instr} "
                    r._r.append(it)  # noqa: SLF001
    run(f"{FIRM} · {title}\tPage ")
    run(field="PAGE")
    run(" of ")
    run(field="NUMPAGES")


_AR = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")


def is_arabic(text: str) -> bool:
    """More Arabic letters than Latin letters."""
    ar = len(_AR.findall(text))
    return ar > 0 and ar >= sum(c.isascii() and c.isalpha() for c in text)


def _rtl_run(r, size: float | None) -> None:  # noqa: ANN001
    """Arabic run: right-to-left, and the complex-script size Word uses for Arabic letters."""
    rpr = r._r.get_or_add_rPr()  # noqa: SLF001
    if size:  # schema order: ... sz, szCs, ..., rtl, cs, ...
        szcs = OxmlElement("w:szCs")
        szcs.set(qn("w:val"), str(int(size * 2)))
        rpr.append(szcs)
    rpr.append(OxmlElement("w:rtl"))


def _add_runs(p, runs: Runs, size: float | None = None) -> None:  # noqa: ANN001
    whole = "".join(t for t, _, _ in runs)
    if is_arabic(whole):  # an Arabic paragraph reads right to left (alignment 'start' becomes the right edge)
        ppr = p._p.get_or_add_pPr()  # noqa: SLF001
        _insert_before(ppr, OxmlElement("w:bidi"), ("adjustRightInd", "snapToGrid", "spacing", "ind",
                                                    "contextualSpacing", "mirrorIndents", "suppressOverlap", "jc",
                                                    "textDirection", "textAlignment", "textboxTightWrap",
                                                    "outlineLvl", "divId", "cnfStyle", "rPr", "sectPr", "pPrChange"))
    for text, bold, italic in runs:
        parts = text.split("\n")
        for i, part in enumerate(parts):
            r = p.add_run(part)
            r.bold, r.italic = bold or None, italic or None
            if size:
                r.font.size = Pt(size)
            if _AR.search(part):
                _rtl_run(r, size)
            if i < len(parts) - 1:
                r.add_break(WD_BREAK.LINE)


def _borders(tbl) -> None:  # noqa: ANN001
    tblpr = tbl._tbl.tblPr  # noqa: SLF001
    b = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{side}")
        for k, v in (("val", "single"), ("sz", "4"), ("space", "0"), ("color", "000000")):
            e.set(qn(f"w:{k}"), v)
        b.append(e)
    _insert_before(tblpr, b, ("shd", "tblLayout", "tblCellMar", "tblLook", "tblCaption", "tblDescription"))
    mar = OxmlElement("w:tblCellMar")
    for side, w in (("top", 40), ("left", 90), ("bottom", 40), ("right", 90)):
        e = OxmlElement(f"w:{side}")
        e.set(qn("w:w"), str(w))
        e.set(qn("w:type"), "dxa")
        mar.append(e)
    _insert_before(tblpr, mar, ("tblLook", "tblCaption", "tblDescription"))


def _insert_before(parent, el, later: tuple[str, ...]) -> None:  # noqa: ANN001
    """Put el before the first child named in `later` (the schema fixes the order of tblPr's children)."""
    for child in parent:
        if child.tag in {qn(f"w:{n}") for n in later}:
            child.addprevious(el)
            return
    parent.append(el)


def _widths(rows: list[list[str]], total: float, pt: float = BODY_PT) -> list[float]:
    """Column widths: every column is at least as wide as its longest word (so no word is broken), and the
    rest of the width goes to the columns with the most text."""
    n = max(len(r) for r in rows)
    cw = pt * 0.0078  # inches per character, average for Aptos (bold header text included)
    pad = 0.15  # cell margins
    need, floor = [], []
    for j in range(n):
        cells = [str(r[j]) if j < len(r) else "" for r in rows]
        longest_word = max((len(w) for c in cells for w in c.split()), default=3)
        floor.append(longest_word * cw + pad)
        need.append(min(max(len(c) for c in cells), 60) * cw + pad)
    if sum(floor) >= total:  # too many columns: shrink in proportion (some words will wrap)
        return [total * f / sum(floor) for f in floor]
    extra = [max(0.0, nd - fl) for nd, fl in zip(need, floor)]
    room = total - sum(floor)
    if sum(extra) <= room:  # everything fits on one line: share the spare room by text length
        w = [nd for nd in need]
        k = total / sum(w)
        return [x * k for x in w]
    return [fl + room * e / sum(extra) for fl, e in zip(floor, extra)]


def _table(doc, rows: list[list], width_in: float, size: float | None = None) -> None:  # noqa: ANN001
    rows = [[c if isinstance(c, (str, list)) else str(c) for c in r] for r in rows if r]
    n = max(len(r) for r in rows)
    rows = [r + [""] * (n - len(r)) for r in rows]
    t = doc.add_table(rows=len(rows), cols=n)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    _borders(t)
    head = "".join(c if isinstance(c, str) else "".join(x[0] for x in c) for c in rows[0])
    if is_arabic(head):  # Arabic table: first column on the right
        _insert_before(t._tbl.tblPr, OxmlElement("w:bidiVisual"),  # noqa: SLF001
                       ("tblStyleRowBandSize", "tblStyleColBandSize", "tblW", "jc", "tblCellSpacing", "tblInd",
                        "tblBorders", "shd", "tblLayout", "tblCellMar", "tblLook"))
    size = size or (BODY_PT if n <= 3 else (10 if n <= 5 else SMALL_PT))
    widths = _widths([[c if isinstance(c, str) else "".join(x[0] for x in c) for c in r] for r in rows], width_in,
                     size)
    for i, r in enumerate(rows):
        tr = t.rows[i]
        trpr = tr._tr.get_or_add_trPr()  # noqa: SLF001
        cs = OxmlElement("w:cantSplit")
        trpr.append(cs)
        if i == 0:
            th = OxmlElement("w:tblHeader")
            trpr.append(th)
        for j, val in enumerate(r):
            cell = tr.cells[j]
            cell.width = Inches(widths[j])
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            if i == 0:
                p.paragraph_format.keep_with_next = True  # never leave the header row alone at a page bottom
            runs = runs_of(val) if isinstance(val, str) else val
            if i == 0:
                runs = [(x[0], True, x[2]) for x in runs]
            _add_runs(p, runs, size)
    grid = t._tbl.tblGrid  # noqa: SLF001
    for j, gc in enumerate(grid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(int(widths[j] * 1440)))
    gap = doc.add_paragraph()  # small gap after a table (Word needs a paragraph between two tables anyway)
    gap.paragraph_format.space_after = Pt(0)
    gap.paragraph_format.line_spacing = Pt(6)
    gap.add_run().font.size = Pt(4)


def _style_num_id(doc, style_name: str) -> str | None:  # noqa: ANN001
    num = doc.styles[style_name].element.find(qn("w:pPr") + "/" + qn("w:numPr") + "/" + qn("w:numId"))
    return None if num is None else num.get(qn("w:val"))


def _restart_numbering(doc, para) -> str | None:  # noqa: ANN001
    """A new numbered list starts again at 1: a new w:num on the same list definition, with a start override."""
    base = _style_num_id(doc, "List Number")
    if base is None:
        return None
    numbering = doc.part.numbering_part.element
    old = next((n for n in numbering.findall(qn("w:num")) if n.get(qn("w:numId")) == base), None)
    if old is None:
        return None
    abstract = old.find(qn("w:abstractNumId")).get(qn("w:val"))
    new_id = str(max(int(n.get(qn("w:numId"))) for n in numbering.findall(qn("w:num"))) + 1)
    num = OxmlElement("w:num")
    num.set(qn("w:numId"), new_id)
    an = OxmlElement("w:abstractNumId")
    an.set(qn("w:val"), abstract)
    num.append(an)
    ov = OxmlElement("w:lvlOverride")
    ov.set(qn("w:ilvl"), "0")
    so = OxmlElement("w:startOverride")
    so.set(qn("w:val"), "1")
    ov.append(so)
    num.append(ov)
    numbering.append(num)
    return new_id


def _set_num(para, num_id: str) -> None:  # noqa: ANN001
    ppr = para._p.get_or_add_pPr()  # noqa: SLF001
    numpr = OxmlElement("w:numPr")
    ilvl = OxmlElement("w:ilvl")
    ilvl.set(qn("w:val"), "0")
    nid = OxmlElement("w:numId")
    nid.set(qn("w:val"), num_id)
    numpr.append(ilvl)
    numpr.append(nid)
    # numPr comes right after pStyle in pPr
    style = ppr.find(qn("w:pStyle"))
    if style is not None:
        style.addnext(numpr)
    else:
        ppr.insert(0, numpr)


def write_docx(blocks: list[tuple], path: Path, footer_title: str, landscape: bool = False) -> None:
    doc = Document()
    for z in doc.settings.element.findall(qn("w:zoom")):
        z.set(qn("w:percent"), "100")  # required by the schema; python-docx's template leaves it out
    _setup(doc, landscape)
    width = 9.0 if landscape else 6.5
    prev, current_num = None, None
    for i_block, b in enumerate(blocks):
        kind = b[0]
        if i_block:
            prev = blocks[i_block - 1][0]
        if kind in ("title", "subtitle"):
            p = doc.add_paragraph(style="Title" if kind == "title" else "Subtitle")
            _add_runs(p, runs_of(b[1]))
        elif kind in ("h1", "h2", "h3"):
            p = doc.add_paragraph(style={"h1": "Heading 1", "h2": "Heading 2", "h3": "Heading 3"}[kind])
            _add_runs(p, [(t, False, False) for t, _, _ in runs_of(b[1])])
        elif kind == "p":
            _add_runs(doc.add_paragraph(), runs_of(b[1]))
        elif kind == "note":
            p = doc.add_paragraph()
            _add_runs(p, [(t, bo, True) for t, bo, _ in runs_of(b[1])], SMALL_PT + 1)
        elif kind in ("bullet", "number"):
            level = min(b[2] if len(b) > 2 else 0, 2)
            base = "List Bullet" if kind == "bullet" else "List Number"
            name = base if level == 0 else f"{base} {level + 1}"
            if name not in [s.name for s in doc.styles]:
                name = base
            para = doc.add_paragraph(style=name)
            if kind == "number" and level == 0 and prev != "number":
                current_num = _restart_numbering(doc, para)
            if kind == "number" and level == 0 and current_num is not None:
                _set_num(para, current_num)
            _add_runs(para, runs_of(b[1]))
        elif kind == "table":
            _table(doc, b[1], width, b[2] if len(b) > 2 else None)
        elif kind == "code":
            for line in b[1].split("\n"):
                p = doc.add_paragraph()
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.left_indent = Inches(0.25)
                r = p.add_run(line.replace(" ", " ") if line.startswith(" ") else line)
                r.font.size = Pt(SMALL_PT + 1)
            doc.add_paragraph().paragraph_format.space_after = Pt(2)
        elif kind == "pagebreak":
            doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    _footer(doc, footer_title)
    doc.core_properties.author = FIRM
    doc.core_properties.title = footer_title
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(path))


# ------------------------------------------------------------------------------------------------ reading

def _p_runs(p) -> Runs:  # noqa: ANN001
    out: Runs = []
    for r in p.runs:
        t = r.text
        if not t:
            continue
        b, i = bool(r.bold or (r.style is not None and r.style.font.bold)), bool(r.italic)
        if out and out[-1][1] == b and out[-1][2] == i:
            out[-1] = (out[-1][0] + t, b, i)
        else:
            out.append((t, b, i))
    return out


def _size(p) -> float:  # noqa: ANN001
    sizes = [r.font.size.pt for r in p.runs if r.text.strip() and r.font.size]
    if not sizes and p.style is not None and p.style.font.size:
        return p.style.font.size.pt
    return max(sizes) if sizes else BODY_PT


def _level(p) -> int:  # noqa: ANN001
    ppr = p._p.pPr  # noqa: SLF001
    if ppr is not None and ppr.numPr is not None and ppr.numPr.ilvl is not None:
        return int(ppr.numPr.ilvl.val)
    return 0


def _is_list(p) -> bool:  # noqa: ANN001
    ppr = p._p.pPr  # noqa: SLF001
    return (ppr is not None and ppr.numPr is not None) or (p.style is not None and "List" in p.style.name)


def _numbered(p, doc) -> bool:  # noqa: ANN001
    """True when the paragraph's list is a numbered (decimal) list, not bullets."""
    try:
        ppr = p._p.pPr  # noqa: SLF001
        num_id = ppr.numPr.numId.val
        lvl = _level(p)
        numbering = doc.part.numbering_part.element
        num = numbering.xpath(f'.//w:num[@w:numId="{num_id}"]')[0]
        abs_id = num.find(qn("w:abstractNumId")).get(qn("w:val"))
        absn = numbering.xpath(f'.//w:abstractNum[@w:abstractNumId="{abs_id}"]')[0]
        fmt = absn.xpath(f'.//w:lvl[@w:ilvl="{lvl}"]/w:numFmt')[0].get(qn("w:val"))
        return fmt not in ("bullet", "none")
    except Exception:  # noqa: BLE001
        return p.style is not None and "Number" in p.style.name


def _cell_text(cell) -> str | Runs:  # noqa: ANN001
    paras = [x for x in cell.paragraphs if x.text.strip()]
    if len(paras) == 1:
        return _p_runs(paras[0])
    runs: Runs = []
    for k, x in enumerate(paras):
        pr = _p_runs(x)
        if k:
            runs.append(("\n", False, False))
        if _is_list(x) and not x.text.strip().startswith("•"):
            runs.append(("• ", False, False))
        runs.extend(pr)
    return runs


def from_docx(path: Path) -> list[tuple]:
    """Read headings, paragraphs, lists and tables in order. Headings are recognised by style, or, in documents
    written with direct formatting, by a short all-bold line in a larger size."""
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    doc = Document(str(path))
    blocks: list[tuple] = []
    seen_title = False
    for el in doc.element.body.iterchildren():
        if el.tag == qn("w:tbl"):
            t = Table(el, doc)
            rows = []
            for tr in t.rows:
                row, last = [], None
                for c in tr.cells:
                    if c._tc is last:  # noqa: SLF001  merged cell repeats
                        continue
                    last = c._tc  # noqa: SLF001
                    row.append(_cell_text(c))
                rows.append(row)
            flat = ["".join(x[0] for x in c) if not isinstance(c, str) else c for r in rows for c in r]
            if len(rows) == 1 and len(rows[0]) == 1 and flat[0].lstrip().startswith(("{", "[")):
                blocks.append(("code", flat[0].strip("\n")))
            elif rows:
                blocks.append(("table", rows))
            continue
        if el.tag != qn("w:p"):
            continue
        p = Paragraph(el, doc)
        text = p.text.strip()
        if not text:
            continue
        sname = p.style.name if p.style is not None else ""
        runs = _p_runs(p)
        all_bold = all(b for t, b, _ in runs if t.strip())
        size = _size(p)
        if sname == "Title" or (not seen_title and size >= 17 and len(text) < 160):
            blocks.append(("title", text))
            seen_title = True
            continue
        if sname == "Subtitle":
            blocks.append(("subtitle", text))
            continue
        m = re.match(r"Heading (\d)", sname)
        if m:
            blocks.append((f"h{min(int(m.group(1)), 3)}", text))
            continue
        if _is_list(p) or text.startswith(("•", "◦", "▪", "- ", "– ")):
            clean = runs
            if text.startswith(("•", "◦", "▪", "– ")):
                first = clean[0]
                clean = [(first[0].lstrip().lstrip("•◦▪–").lstrip(), first[1], first[2])] + clean[1:]
            kind = "number" if (_is_list(p) and _numbered(p, doc)) else "bullet"
            blocks.append((kind, clean, _level(p)))
            continue
        if all_bold and len(text) < 140 and size >= 12.5:
            if blocks and blocks[-1][0] == "title" and size < 14 and not re.match(r"\d", text):
                blocks.append(("subtitle", text))
            else:
                blocks.append(("h1" if (size >= 15 or re.match(r"^\d+\.\s", text)) else "h2", text))
            continue
        if all_bold and len(text) < 100 and not text.endswith((".", ":")) and re.match(r"^\d+\.\d+", text):
            blocks.append(("h2", text))
            continue
        if seen_title and len(blocks) == 1 and size < 17 and not all_bold and len(text) < 220:
            blocks.append(("subtitle", text))  # the line right under the title
            continue
        blocks.append(("p", runs))
    return blocks


def from_markdown(md: str) -> list[tuple]:
    """Markdown subset used in this project: # headings, paragraphs, - / 1. lists (nested by indent), | tables,
    ``` code, *italic* lines, **bold**."""
    blocks: list[tuple] = []
    lines = md.splitlines()
    i, para = 0, []

    def flush() -> None:
        if para:
            blocks.append(("p", " ".join(x.strip() for x in para)))
            para.clear()
    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if s.startswith("```"):
            flush()
            j = i + 1
            code = []
            while j < len(lines) and not lines[j].strip().startswith("```"):
                code.append(lines[j])
                j += 1
            blocks.append(("code", "\n".join(code)))
            i = j + 1
            continue
        m = re.match(r"^(#{1,6})\s+(.*)", s)
        if m:
            flush()
            level = len(m.group(1))
            text = m.group(2).strip()
            if level == 1 and not any(b[0] == "title" for b in blocks):
                blocks.append(("title", text))
            else:
                blocks.append((f"h{min(max(level - 1, 1), 3)}", text))
            i += 1
            continue
        if s.startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{2,}", lines[i + 1]):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                if not re.match(r"^\s*\|?\s*:?-{2,}", lines[i]):
                    rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            blocks.append(("table", rows))
            continue
        m = re.match(r"^(\s*)([-*+]|\d+[.)])\s+(.*)", ln)
        if m:  # "**Bold** text" does not match: a bullet mark needs a space after it
            flush()
            level = len(m.group(1).replace("\t", "    ")) // 2
            text = m.group(3)
            j = i + 1
            while j < len(lines) and lines[j].strip() and not re.match(r"^\s*([-*+]|\d+[.)])\s+", lines[j]) \
                    and lines[j].startswith(" ") and not lines[j].strip().startswith("|"):
                text += " " + lines[j].strip()
                j += 1
            blocks.append(("number" if m.group(2)[0].isdigit() else "bullet", text, min(level, 2)))
            i = j
            continue
        if not s or re.match(r"^-{3,}$|^\*{3,}$", s):
            flush()
            i += 1
            continue
        if re.match(r"^\*[^*].*\*$", s) and not para:
            flush()
            blocks.append(("subtitle" if len(blocks) == 1 and blocks[0][0] == "title" else "note", s.strip("*")))
            i += 1
            continue
        para.append(s)
        i += 1
    flush()
    return blocks


def retitle(blocks: list[tuple], title: str, subtitle: str | None = None) -> list[tuple]:
    """Replace the document's title (and subtitle) with the house ones; keep everything else."""
    body = [b for b in blocks if b[0] != "title"]
    if subtitle is not None:
        body = [b for b in body if b[0] != "subtitle"]
    out = [("title", title)]
    if subtitle:
        out.append(("subtitle", subtitle))
    return out + copy.deepcopy(body)
