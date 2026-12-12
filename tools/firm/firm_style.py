"""FWG firm house style, shared by every generated document (Word, PDF, Excel, charts).

Word's standard theme fonts: Aptos (Body), Arial (Body CS), Aptos Display (Headings), Times New Roman (Headings CS).
Body 11 pt. Black only (grey is used only to tell chart bars apart). US Letter, 1 inch margins. Tables: thin black
frame on every cell, bold header row, no fill.
"""

from __future__ import annotations

from pathlib import Path

BODY_FONT, BODY_CS = "Aptos", "Arial"
HEAD_FONT, HEAD_CS = "Aptos Display", "Times New Roman"
BODY_PT, SMALL_PT, TITLE_PT, H1_PT, H2_PT, H3_PT = 11, 9, 20, 16, 13, 11
FIRM = "FWG"
BLACK = "000000"
GREYS = ["#000000", "#5a5a5a", "#9a9a9a", "#d0d0d0"]  # chart bars, darkest first
HATCH = ["", "", "", "////"]  # the lightest bar also gets a hatch so it reads in print

_DFONTS = Path("/Applications/Microsoft Word.app/Contents/Resources/DFonts")
_SUPP = Path("/System/Library/Fonts/Supplemental")
TTF = {  # reportlab name -> file. Aptos Display is not installed on this Mac: PDF headings use Aptos Bold.
    "Aptos": _DFONTS / "Aptos.ttf", "Aptos-Bold": _DFONTS / "Aptos-Bold.ttf",
    "Aptos-Italic": _DFONTS / "Aptos-Italic.ttf", "Aptos-BoldItalic": _DFONTS / "Aptos-Bold-Italic.ttf",
    "Arial": _SUPP / "Arial.ttf", "TimesNewRoman": _SUPP / "Times New Roman.ttf",
}


# ---------------------------------------------------------------- PDF (reportlab)

def pdf_setup():  # noqa: ANN201
    """Register the fonts and return (styles, helpers) for reportlab documents."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    for name, f in TTF.items():
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name, str(f)))
    pdfmetrics.registerFontFamily("Aptos", normal="Aptos", bold="Aptos-Bold", italic="Aptos-Italic",
                                  boldItalic="Aptos-BoldItalic")
    k = colors.black
    S = {
        "title": ParagraphStyle("title", fontName="Aptos-Bold", fontSize=TITLE_PT, leading=TITLE_PT * 1.25,
                                textColor=k, spaceAfter=4),
        "sub": ParagraphStyle("sub", fontName="Aptos", fontSize=BODY_PT, leading=BODY_PT * 1.35, textColor=k,
                              spaceAfter=14),
        "h": ParagraphStyle("h", fontName="Aptos-Bold", fontSize=H1_PT, leading=H1_PT * 1.25, textColor=k,
                            spaceBefore=12, spaceAfter=6, keepWithNext=1),
        "h2": ParagraphStyle("h2", fontName="Aptos-Bold", fontSize=H2_PT, leading=H2_PT * 1.25, textColor=k,
                             spaceBefore=10, spaceAfter=4, keepWithNext=1),
        "p": ParagraphStyle("p", fontName="Aptos", fontSize=BODY_PT, leading=BODY_PT * 1.35, textColor=k,
                            alignment=TA_LEFT, spaceAfter=6),
        "bullet": ParagraphStyle("bullet", fontName="Aptos", fontSize=BODY_PT, leading=BODY_PT * 1.35,
                                 textColor=k, leftIndent=14, bulletIndent=2, spaceAfter=4),
        "small": ParagraphStyle("small", fontName="Aptos", fontSize=SMALL_PT, leading=SMALL_PT * 1.3,
                                textColor=k),
        "cell": ParagraphStyle("cell", fontName="Aptos", fontSize=SMALL_PT, leading=SMALL_PT * 1.25, textColor=k),
        "cellb": ParagraphStyle("cellb", fontName="Aptos-Bold", fontSize=SMALL_PT, leading=SMALL_PT * 1.25,
                                textColor=k),
        "tile_n": ParagraphStyle("tile_n", fontName="Aptos-Bold", fontSize=18, leading=22, textColor=k),
        "tile_l": ParagraphStyle("tile_l", fontName="Aptos", fontSize=SMALL_PT, leading=SMALL_PT * 1.25,
                                 textColor=k),
    }
    return S, letter, inch


def pdf_table(rows: list[list], widths: list[float], S: dict, header: bool = True):  # noqa: ANN201
    """The house table: thin black frame on every cell, bold header row repeated on each page, no fill."""
    from reportlab.lib import colors
    from reportlab.platypus import Paragraph, Table, TableStyle

    data = [[c if not isinstance(c, str) else Paragraph(c, S["cellb"] if (header and i == 0) else S["cell"])
             for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.black), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                           ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]))
    return t


def pdf_tiles(items: list[tuple[str, str]], width: float, S: dict):  # noqa: ANN201
    """Headline numbers in a row of framed boxes."""
    from reportlab.lib import colors
    from reportlab.platypus import Paragraph, Table, TableStyle

    cells = [[Paragraph(n, S["tile_n"]), Paragraph(lab, S["tile_l"])] for n, lab in items]
    t = Table([cells], colWidths=[width / len(items)] * len(items))
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.5, colors.black),
                           ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.black),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                           ("LEFTPADDING", (0, 0), (-1, -1), 6), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    return t


def pdf_footer(title: str):  # noqa: ANN201
    """Footer on every page: firm, document title, page number (same as the Word documents)."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.units import inch

    def draw(canvas, doc) -> None:  # noqa: ANN001
        canvas.saveState()
        canvas.setFont("Aptos", SMALL_PT)
        canvas.setFillColor(colors.black)
        canvas.setStrokeColor(colors.black)
        canvas.setLineWidth(0.5)
        canvas.line(inch, 0.75 * inch, letter[0] - inch, 0.75 * inch)
        canvas.drawString(inch, 0.55 * inch, f"{FIRM} · {title}")
        canvas.drawRightString(letter[0] - inch, 0.55 * inch, f"Page {doc.page}")
        canvas.restoreState()
    return draw


def pdf_doc(path: Path, title: str):  # noqa: ANN201
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate

    return SimpleDocTemplate(str(path), pagesize=letter, leftMargin=inch, rightMargin=inch, topMargin=inch,
                             bottomMargin=inch, title=title, author=FIRM)


def pdf_image(buf, width: float):  # noqa: ANN001, ANN201
    from reportlab.platypus import Image
    from PIL import Image as PILImage

    w, h = PILImage.open(buf).size
    buf.seek(0)
    return Image(buf, width=width, height=width * h / w)


# ---------------------------------------------------------------- charts (matplotlib)

def mpl_setup() -> None:
    import matplotlib
    from matplotlib import font_manager

    for name in ("Aptos", "Aptos-Bold"):
        font_manager.fontManager.addfont(str(TTF[name]))
    matplotlib.rcParams.update({"font.family": "Aptos", "font.size": 9, "text.color": "black",
                                "axes.labelcolor": "black", "xtick.color": "black", "ytick.color": "black",
                                "axes.edgecolor": "black", "axes.titleweight": "bold"})


def mpl_axes_style(ax) -> None:  # noqa: ANN001
    ax.grid(axis="x", color="#d9d9d9", linewidth=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("black")
    ax.tick_params(axis="y", length=0)


# ---------------------------------------------------------------- Excel (openpyxl)

def xlsx_styles():  # noqa: ANN201
    from openpyxl.styles import Alignment, Border, Font, Side

    thin = Side(style="thin", color=BLACK)
    return {
        "title": Font(name=HEAD_FONT, size=TITLE_PT - 4, bold=True, color=BLACK),
        "h": Font(name=HEAD_FONT, size=H2_PT, bold=True, color=BLACK),
        "head": Font(name=BODY_FONT, size=BODY_PT, bold=True, color=BLACK),
        "body": Font(name=BODY_FONT, size=BODY_PT, color=BLACK),
        "small": Font(name=BODY_FONT, size=SMALL_PT, color=BLACK, italic=True),
        "border": Border(left=thin, right=thin, top=thin, bottom=thin),
        "wrap": Alignment(wrap_text=True, vertical="top"),
        "center": Alignment(wrap_text=True, vertical="center", horizontal="center"),
    }
