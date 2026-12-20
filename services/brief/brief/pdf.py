"""PDF of the brief (reportlab). Page 1 is the summary; the appendix starts on page 2.

Arabic: reshaped (arabic_reshaper) and put in visual order (python-bidi) line by line, after wrapping in logical
order, so long Arabic text wraps correctly. 'ar' lays tables out right to left; 'both' shows labels in both
languages and each value in its own direction. Black and grey only: no colour means good or bad.
"""

from __future__ import annotations

import io
import os
from dataclasses import dataclass

import arabic_reshaper
from bidi.algorithm import get_display  # the pure-Python algorithm mirrors brackets
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import (
    Flowable,
    KeepTogether,
    PageBreak,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from brief.errors import ServiceError
from brief.labels import _AR as AR_LETTER
from brief.labels import CHANNELS, DOC_TYPES, STATUS, L, fmt_date
from brief.schemas import BriefContent, PatientText, RecordedRow
from brief.test_names import STATUS as FLAG_WORDS
from brief.test_names import flag_direction, plain_name

FONT, BOLD = "BriefSans", "BriefSans-Bold"
FONT_CANDIDATES = [
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
    ("/usr/share/fonts/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"),
]
PAGE = A4
MARGIN = 14 * mm
WIDTH = PAGE[0] - 2 * MARGIN
GREY = colors.Color(0.35, 0.35, 0.35)
LINE = colors.Color(0.55, 0.55, 0.55)
SHADE = colors.Color(0.93, 0.93, 0.93)

_registered: tuple[str, str] | None = None


def register_fonts(regular: str = "", bold: str = "") -> None:
    """Register a font pair with Latin and Arabic letters. Fails closed: no such font, no PDF."""
    global _registered
    pairs = [(regular, bold or regular)] if regular else FONT_CANDIDATES
    for r, b in pairs:
        if os.path.isfile(r) and os.path.isfile(b):
            if _registered == (r, b):
                return
            pdfmetrics.registerFont(TTFont(FONT, r))
            pdfmetrics.registerFont(TTFont(BOLD, b))
            _registered = (r, b)
            return
    raise ServiceError("internal_error", "No font with Arabic letters is installed; the brief was not made.")


def has_arabic(s: str) -> bool:
    return bool(AR_LETTER.search(s))


def visual(s: str, rtl: bool) -> str:
    if not has_arabic(s):
        return s
    # direction marks (LRM, RLM) steer the order, then go: the font has no glyph for them
    return get_display(arabic_reshaper.reshape(s), base_dir="R" if rtl else "L").replace("\u200e", "").replace(
        "\u200f", "")


def _rtl_text(s: str) -> bool:
    ar = len(AR_LETTER.findall(s))
    return ar > 0 and ar >= sum(c.isascii() and c.isalpha() for c in s)


class BText(Flowable):
    """Wrapped text, one or more paragraphs ('\\n'), each in its own direction."""

    def __init__(self, text: str, size: float = 8.5, bold: bool = False, align: str = "auto",
                 color=colors.black, leading: float | None = None) -> None:
        super().__init__()
        self.text, self.size, self.font = text or "", size, BOLD if bold else FONT
        self.align, self.color = align, color
        self.leading = leading or size * 1.25
        self._lines: list[tuple[str, bool]] = []

    def _w(self, s: str) -> float:
        return pdfmetrics.stringWidth(s, self.font, self.size)

    def _wrap_para(self, para: str, width: float) -> list[tuple[str, bool]]:
        # In a right-aligned (Arabic) block any Arabic makes the line right-to-left, even when an English name
        # or e-mail has more letters; otherwise the direction follows the letters.
        rtl = _rtl_text(para) or (self.align == "right" and has_arabic(para))
        words, lines, cur = para.split(), [], ""
        for w in words:
            cand = f"{cur} {w}" if cur else w
            if self._w(visual(cand, rtl)) <= width or not cur:
                cur = cand
            else:
                lines.append(cur)
                cur = w
            while self._w(visual(cur, rtl)) > width and len(cur) > 1:  # one very long word: cut it
                cut = len(cur) - 1
                while cut > 1 and self._w(visual(cur[:cut], rtl)) > width:
                    cut -= 1
                lines.append(cur[:cut])
                cur = cur[cut:]
        if cur or not lines:
            lines.append(cur)
        return [(visual(x, rtl), rtl) for x in lines]

    def wrap(self, aw: float, ah: float) -> tuple[float, float]:
        self._aw = aw
        self._lines = [ln for para in self.text.split("\n") for ln in self._wrap_para(para, aw)]
        self.height = len(self._lines) * self.leading
        return aw, self.height

    def split(self, aw: float, ah: float) -> list[Flowable]:
        self.wrap(aw, ah)
        n = int(ah // self.leading)
        if n <= 0 or n >= len(self._lines):
            return []
        a, b = BText("", self.size, self.font == BOLD, self.align, self.color, self.leading), \
            BText("", self.size, self.font == BOLD, self.align, self.color, self.leading)
        a._fixed, b._fixed = self._lines[:n], self._lines[n:]
        return [_Fixed(a), _Fixed(b)]

    def draw(self) -> None:
        self._draw_lines(self._lines)

    def _draw_lines(self, lines: list[tuple[str, bool]]) -> None:
        c = self.canv
        c.setFont(self.font, self.size)
        c.setFillColor(self.color)
        y = self.height - self.size
        for s, rtl in lines:
            align = self.align if self.align != "auto" else ("right" if rtl else "left")
            if align == "right":
                c.drawRightString(self._aw, y, s)
            elif align == "center":
                c.drawCentredString(self._aw / 2, y, s)
            else:
                c.drawString(0, y, s)
            y -= self.leading


class _Fixed(Flowable):
    def __init__(self, bt: BText) -> None:
        super().__init__()
        self.bt = bt

    def wrap(self, aw: float, ah: float) -> tuple[float, float]:
        self.bt._aw, self.bt.height = aw, len(self.bt._fixed) * self.bt.leading
        return aw, self.bt.height

    def draw(self) -> None:
        self.bt.canv = self.canv
        self.bt._draw_lines(self.bt._fixed)


# ---------------- layout helpers ----------------


@dataclass
class Ctx:
    lang: str
    one_page: bool = False

    @property
    def rtl(self) -> bool:
        return self.lang == "ar"

    @property
    def dlang(self) -> str:  # dates: Arabic months only in an all-Arabic brief
        return "ar" if self.lang == "ar" else "en"

    def lab(self, key: str, **kw: object) -> str:
        if self.one_page and f"{key}_one" in L:
            key = f"{key}_one"
        en, ar = L[key]
        en, ar = en.format(**kw), ar.format(**kw)
        return {"en": en, "ar": ar}.get(self.lang, f"{en}\n{ar}")

    def lab1(self, key: str, **kw: object) -> str:
        """Same as lab: English and Arabic never share one line (mixed lines reorder badly)."""
        return self.lab(key, **kw)

    def tr_label(self, lang: str) -> str:
        return L["translated"][1 if lang == "ar" else 0]

    def date(self, s: str | None) -> str:
        return fmt_date(s, self.dlang) or "–"

    def align(self) -> str:
        return {"en": "left", "ar": "right"}.get(self.lang, "auto")

    def cell(self, text: str | None, size: float = 8, bold: bool = False, color=colors.black) -> BText:
        return BText(text if text not in (None, "") else "–", size, bold, self.align(), color)

    def head(self, text: str) -> BText:
        return BText(text, 7.5, True, self.align())

    def row(self, cells: list) -> list:
        return list(reversed(cells)) if self.rtl else cells

    def widths(self, ws: list[float]) -> list[float]:
        return list(reversed(ws)) if self.rtl else ws


def src_text(ns: list[int]) -> str:
    return ", ".join(f"[{n}]" for n in ns) if ns else "–"


def heading(ctx: Ctx, key: str, size: float = 10.5, **kw: object) -> Flowable:
    if ctx.lang != "both":
        return BText(ctx.lab(key, **kw), size, True, ctx.align())
    en, ar = L[key]
    t = Table([[BText(en.format(**kw), size, True, "left"), BText(ar.format(**kw), size, True, "right")]],
              colWidths=[WIDTH / 2, WIDTH / 2])
    t.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                           ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
    return t


def test_cell(ctx: Ctx, printed: str, size: float = 8) -> list:
    """The test as the app names it, with the name the lab printed under it when they differ."""
    names = plain_name(printed)
    if not names:
        return [ctx.cell(printed, size, bold=True)]
    shown = {"en": names[0], "ar": names[1]}.get(ctx.lang, f"{names[0]}\n{names[1]}")
    out = [ctx.cell(shown, size, bold=True)]
    if all(n.casefold() != printed.strip().casefold() for n in names):
        out.append(BText(printed, size - 1, False, ctx.align(), GREY))
    return out


def flag_cell(ctx: Ctx, flag: str | None) -> list:
    """The flag exactly as printed, and under it an arrow and the words for H or L. From the flag only."""
    if not flag:
        return [ctx.cell(None)]
    d = flag_direction(flag)
    if not d:
        return [ctx.cell(flag)]
    en, ar = FLAG_WORDS[d]
    return [ctx.cell(flag, bold=True), BText({"en": en, "ar": ar}.get(ctx.lang, f"{en}\n{ar}"), 7.5, False,
                                              ctx.align())]


def grid(ctx: Ctx, header: list[str] | None, rows: list[list], widths_mm: list[float],
         spans: list[tuple[int, int]] | None = None, shade_rows: list[int] | None = None) -> Table:
    """A framed table. header: column labels; rows: cells (BText or str). spans: (row, n) rows spanning all."""
    ws = [w * mm for w in widths_mm]
    scale = WIDTH / sum(ws)
    ws = [w * scale for w in ws]
    data = []
    if header:
        data.append(ctx.row([ctx.head(h) for h in header]))
    span_rows = {r for r, _n in spans or []}
    for i, r in enumerate(rows):
        cells = [x if isinstance(x, (Flowable, list)) else ctx.cell(x) for x in r]
        data.append(cells if i in span_rows else ctx.row(cells))  # a spanning row keeps its text in cell 0
    t = Table(data, colWidths=ctx.widths(ws), repeatRows=1 if header else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
          ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]
    if header:
        st.append(("BACKGROUND", (0, 0), (-1, 0), SHADE))
    off = 1 if header else 0
    for r, _n in spans or []:
        st.append(("SPAN", (0, r + off), (-1, r + off)))
    for r in shade_rows or []:
        st.append(("BACKGROUND", (0, r + off), (-1, r + off), SHADE))
    t.setStyle(TableStyle(st))
    return t


def ptext(ctx: Ctx, p: PatientText, translation: bool = True) -> BText:
    s = p.original
    if p.translation and not translation:
        s += f"\n({ctx.lab1('tr_in_appendix')})"
    elif p.translation:
        s += f"\n({ctx.tr_label(p.translation_language or 'en')}) {p.translation}"
    elif p.translation_failed:
        s += f"\n({ctx.lab1('translation_failed')})"
    return BText(s, 8.5, False, "auto" if ctx.lang == "both" else ctx.align())


def _status(ctx: Ctx, r: RecordedRow) -> str:
    codes = [x for x in (r.status, r.verification) if x]
    if not codes:
        return ctx.lab("status_not_stated")
    en = ", ".join(STATUS.get(x, (x, x))[0] for x in codes)
    ar = "، ".join(STATUS.get(x, (x, x))[1] for x in codes)
    return {"en": en, "ar": ar}.get(ctx.lang, f"{en}\n{ar}")


def _recorded_grid(ctx: Ctx, rows: list[RecordedRow]) -> Table:
    """Allergies and conditions from the documents: as written, with their status as written (draft, D128)."""
    body = [[ctx.cell(r.name, bold=True), ctx.lab(f"k_{r.kind}"), r.details, _status(ctx, r), ctx.date(r.last_seen),
             src_text(r.sources)] for r in rows]
    hdr = [ctx.lab("c_item"), ctx.lab("c_kind"), ctx.lab("c_details"), ctx.lab("c_status"), ctx.lab("c_last_seen"),
           ctx.lab("c_src")]
    return grid(ctx, hdr, body, [46, 20, 44, 30, 26, 14])


def _change(ctx: Ctx, r) -> str | None:
    if r.difference is None:
        return None
    pct = f" ({r.percent}%)" if r.percent is not None else ""
    return f"{r.difference}{pct}\n{ctx.lab('in_days', d=r.days)}"


def _vu(value: str | None, unit: str | None) -> str | None:
    if value is None:
        return None
    return f"{value} {unit}" if unit else value


# ---------------- page 1 ----------------


def page1(ctx: Ctx, c: BriefContent) -> list[Flowable]:
    s: list[Flowable] = []
    p1 = c.page1
    s += [heading(ctx, "title", 15), Spacer(0, 2)]
    if c.suggestions and not c.suggestions_approved:
        s += [_banner(ctx, ctx.lab("preview")), Spacer(0, 3)]
    for lg in (["en", "ar"] if ctx.lang == "both" else [ctx.lang]):
        one = Ctx(lg)
        label = c.period_label_ar if lg == "ar" else c.period_label_en
        if c.period_months is not None:
            period = f"{c.period_months} {one.lab('months')} ({one.date(c.period_from)} – {one.date(c.as_of)})"
        elif label.startswith(("Last", "آخر")):
            period = f"{label} ({one.date(c.period_from)} – {one.date(c.as_of)})"
        else:
            period = label
        meta = [f"{one.lab('brief_date')}: {one.date(c.as_of)}", f"{one.lab('period')}: {period}"]
        if c.name:
            meta.append(f"{one.lab('name')}: {c.name}")
        if c.age:
            meta.append(f"{one.lab('age')}: {c.age}")
        s.append(BText("   ·   ".join(meta), 8, False, one.align()))
    s += [BText(ctx.lab("prepared"), 7.5, False, ctx.align() if ctx.lang != "both" else "auto", GREY),
          Spacer(0, 5)]

    # B + D: what the patient says
    s += [grid(ctx, None, _patient_rows(ctx, c, translation=not p1.translations_in_appendix), [42, 138]),
          Spacer(0, 6)]

    # suggested questions (D139): the preview's suggestions, or the ones the patient approved
    if c.suggestions or p1.more_suggestions:
        block = [heading(ctx, "suggested_ok" if c.suggestions_approved else "suggested"), Spacer(0, 2)]
        lines = []
        for i, q in enumerate(c.suggestions):
            texts = [x for x in ((q.en, q.ar) if ctx.lang == "both" else (q.ar or q.en,) if ctx.lang == "ar"
                                 else (q.en or q.ar,)) if x]
            lines.append(f"{i + 1}. " + "\n".join(texts))
        if lines:
            block.append(grid(ctx, None, [[BText("\n".join(lines), 8.5, False,
                                                 "auto" if ctx.lang == "both" else ctx.align())]], [180]))
        if p1.more_suggestions:
            block.append(BText(ctx.lab1("more_suggested", n=p1.more_suggestions), 7.5, False, ctx.align(), GREY))
        block.append(BText(ctx.lab1("suggested_note"), 7, False, ctx.align() if ctx.lang != "both" else "auto", GREY))
        s += [KeepTogether(block), Spacer(0, 6)]

    # draft (D128): allergies and conditions in the documents, apart from what the patient typed
    if p1.recorded or p1.more_recorded or p1.more_recorded_allergies:
        block = [heading(ctx, "recorded"), Spacer(0, 2)]
        if p1.recorded:
            block.append(_recorded_grid(ctx, p1.recorded))
        if p1.more_recorded_allergies:
            block.append(BText(ctx.lab1("more_recorded_allergies", n=p1.more_recorded_allergies), 8, True,
                               ctx.align()))
        if p1.more_recorded:
            block.append(BText(ctx.lab1("more_recorded", n=p1.more_recorded), 7.5, False, ctx.align(), GREY))
        s += [KeepTogether(block), Spacer(0, 6)]

    # C: medicines
    if p1.confirmed_medications or p1.other_medications or p1.unconfirmed_medications:
        mrows, spans, shade = [], [], []
        if p1.confirmed_medications or p1.other_medications:
            spans.append((len(mrows), 5)); shade.append(len(mrows))
            mrows.append([BText(ctx.lab1("taking_now"), 7.5, True, ctx.align()), "", "", "", ""])
            for m in p1.confirmed_medications:
                mrows.append([ctx.cell(m.name, bold=True), m.dosage, m.frequency, ctx.date(m.last_seen),
                              src_text(m.sources)])
            for o in p1.other_medications:
                mrows.append([ctx.cell(o, bold=True), ctx.cell(ctx.lab1("patient_added"), 7.5, color=GREY),
                              "", "", ""])
        if p1.unconfirmed_medications:
            spans.append((len(mrows), 5)); shade.append(len(mrows))
            mrows.append([BText(ctx.lab1("not_confirmed"), 7.5, True, ctx.align()), "", "", "", ""])
            for m in p1.unconfirmed_medications:
                mrows.append([m.name, m.dosage, m.frequency, ctx.date(m.last_seen), src_text(m.sources)])
        hdr = [ctx.lab("c_medicine"), ctx.lab("c_dose"), ctx.lab("c_freq"), ctx.lab("c_last_seen"),
               ctx.lab("c_src")]
        block = [heading(ctx, "medicines"), Spacer(0, 2), grid(ctx, hdr, mrows, [62, 36, 40, 26, 16], spans, shade)]
        if p1.more_unconfirmed:
            block.append(BText(ctx.lab1("more_meds", n=p1.more_unconfirmed), 7.5, False, ctx.align(), GREY))
        s += [KeepTogether(block), Spacer(0, 6)]
    elif p1.more_unconfirmed:  # every medicine row was left off to make the page fit
        s += [KeepTogether([heading(ctx, "medicines"), Spacer(0, 2),
                            BText(ctx.lab1("more_meds", n=p1.more_unconfirmed), 7.5, False, ctx.align(), GREY)]),
              Spacer(0, 6)]

    # E: results
    if p1.tests:
        trows = [[test_cell(ctx, r.name), _vu(r.value, r.unit), ctx.date(r.date), flag_cell(ctx, r.flag),
                  r.reference_range,
                  f"{_vu(r.previous_value, r.unit)}\n{ctx.date(r.previous_date)}" if r.previous_value else None,
                  _change(ctx, r), src_text(r.sources)] for r in p1.tests]
        hdr = [ctx.lab("c_test"), ctx.lab("c_value"), ctx.lab("c_date"), ctx.lab("c_flag"), ctx.lab("c_range"),
               ctx.lab("c_previous"), ctx.lab("c_change"), ctx.lab("c_src")]
        block = [heading(ctx, "results"), Spacer(0, 2), grid(ctx, hdr, trows, [36, 22, 19, 24, 21, 22, 24, 12])]
        if p1.more_tests:
            block.append(BText(ctx.lab1("more_tests", n=p1.more_tests), 7.5, False, ctx.align(), GREY))
        s += [KeepTogether(block), Spacer(0, 6)]
    elif p1.more_tests:  # every result row moved to the appendix to make page 1 fit
        s += [KeepTogether([heading(ctx, "results"), Spacer(0, 2),
                            BText(ctx.lab1("more_tests", n=p1.more_tests), 7.5, False, ctx.align(), GREY)]),
              Spacer(0, 6)]

    # F: vitals
    if p1.vitals:
        vrows = [[ctx.cell(v.name, bold=True), _vu(v.value, v.unit), ctx.date(v.date),
                  f"{_vu(v.previous_value, v.unit)}\n{ctx.date(v.previous_date)}" if v.previous_value else None,
                  src_text(v.sources)] for v in p1.vitals]
        hdr = [ctx.lab("c_vital"), ctx.lab("c_value"), ctx.lab("c_date"), ctx.lab("c_previous"), ctx.lab("c_src")]
        s += [KeepTogether([heading(ctx, "vitals"), Spacer(0, 2), grid(ctx, hdr, vrows, [50, 40, 34, 40, 16])]),
              Spacer(0, 6)]

    # H: points to check
    if p1.checks:
        lines = [_check_text(ctx, ch) for ch in p1.checks]
        more = len(c.appendix.checks) - len(p1.checks)
        block = [heading(ctx, "checks"), Spacer(0, 2)] + \
            [BText(f"• {x}", 8, False, "auto" if ctx.lang == "both" else ctx.align()) for x in lines]
        if more > 0:
            block.append(BText(ctx.lab1("more_checks", n=more), 7.5, False, ctx.align(), GREY))
        s += [KeepTogether(block), Spacer(0, 4)]
    if c.appendix.visits and not ctx.one_page:
        s.append(BText(ctx.lab1("visits_page2"), 7.5, False, ctx.align(), GREY))
    if ctx.one_page:  # no appendix: the documents cited on this page, so [n] can be traced
        s += [Spacer(0, 3), BText(_sources_line(ctx, c), 7, False, ctx.align() if ctx.lang != "both" else "left",
                                  GREY)]
    return s


def _banner(ctx: Ctx, text: str) -> Table:
    t = Table([[BText(text, 8.5, True, "auto" if ctx.lang == "both" else ctx.align())]], colWidths=[WIDTH])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1, colors.black), ("BACKGROUND", (0, 0), (-1, -1), SHADE),
                           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return t


def cited(c: BriefContent) -> list[int]:
    p1 = c.page1
    ns: set[int] = set()
    for rows in (p1.tests, p1.confirmed_medications, p1.unconfirmed_medications, p1.vitals, p1.recorded):
        for r in rows:
            ns.update(r.sources)
    return sorted(ns)


def _sources_line(ctx: Ctx, c: BriefContent) -> str:
    by_n = {d.n: d for d in c.appendix.documents}
    lg = "ar" if ctx.lang == "ar" else "en"
    parts = []
    for n in cited(c):
        d = by_n.get(n)
        if d is None:
            continue
        kind = DOC_TYPES.get(d.document_type, DOC_TYPES["other"])[1 if lg == "ar" else 0]
        date_s = ctx.date(d.date) if d.date else None
        org = f"{d.organization}\u200e" if d.organization and lg == "ar" else d.organization  # LRM: ")" stays put
        order = (date_s, kind, org) if lg == "ar" else (kind, org, date_s)  # in Arabic the Latin name goes last
        parts.append(f"[{n}] " + " · ".join(x for x in order if x))
    head = L["sources"][1 if lg == "ar" else 0]
    # one document per line: an Arabic line with Latin clinic names in it reorders badly when it wraps
    return f"{head}:\n" + ("\n".join(parts) if parts else "–")


def _patient_rows(ctx: Ctx, c: BriefContent, translation: bool) -> list[list]:
    """What the patient says (reason, symptoms, questions, allergies, conditions) as label | text rows."""
    rows = []
    names = {"reason": "reason", "symptoms": "symptoms"}
    qs = [x for x in c.patient_text if x.field.startswith("question_")]
    for x in c.patient_text:
        if x.field in names:
            rows.append([ctx.head(ctx.lab(names[x.field])), ptext(ctx, x, translation)])
    if qs:
        def q_line(i: int, q: PatientText) -> str:
            line = f"{i + 1}. {q.original}"
            if q.translation and translation:
                line += f"\n({ctx.tr_label(q.translation_language or 'en')}) {q.translation}"
            elif q.translation:
                line += f"\n({ctx.lab1('tr_in_appendix')})"
            return line
        qcell = BText("\n".join(q_line(i, q) for i, q in enumerate(qs)), 8.5, False,
                      "auto" if ctx.lang == "both" else ctx.align())
        rows.append([ctx.head(ctx.lab("questions")), qcell])
    for key, val in (("allergies", c.allergies), ("conditions", c.conditions)):
        rows.append([ctx.head(ctx.lab(key)),
                     ptext(ctx, val, translation) if val else ctx.cell(ctx.lab1("none_given"), 8.5)])
    return rows


def _check_text(ctx: Ctx, ch) -> str:
    return {"en": ch.en, "ar": ch.ar}.get(ctx.lang, f"{ch.en}\n{ch.ar}")


# ---------------- appendix ----------------


def appendix(ctx: Ctx, c: BriefContent) -> list[Flowable]:
    a = c.appendix
    s: list[Flowable] = [heading(ctx, "appendix", 13), Spacer(0, 6)]
    if c.page1.translations_in_appendix:
        s += [heading(ctx, "patient_words"), Spacer(0, 2),
              grid(ctx, None, _patient_rows(ctx, c, translation=True), [42, 138]), Spacer(0, 6)]
    if a.visits:
        s += [heading(ctx, "visits"), Spacer(0, 2)]
        for v in a.visits:
            rows = [[ctx.head(ctx.lab("c_date")), ctx.cell(" · ".join(x for x in (ctx.date(v.date), v.clinic,
                                                                                      v.title) if x and x != "–")
                                                             or "–", 8.5, True)],
                    [ctx.head(ctx.lab("v_assessment")), BText(v.assessment or "–", 8.5, False,
                                                              "auto" if ctx.lang == "both" else ctx.align())]]
            for key, items in (("v_started", v.started), ("v_changed", v.changed), ("v_stopped", v.stopped),
                               ("v_tests", v.tests_ordered)):
                if items:
                    rows.append([ctx.head(ctx.lab(key)), ctx.cell("; ".join(items), 8.5)])
            s += [KeepTogether([grid(ctx, None, rows, [42, 138])]), Spacer(0, 4)]
        s.append(Spacer(0, 4))
    if a.recorded:
        s += [heading(ctx, "all_recorded"), Spacer(0, 2), _recorded_grid(ctx, a.recorded), Spacer(0, 6)]
    if a.tests:
        rows, spans, shade = [], [], []
        for t in a.tests:
            spans.append((len(rows), 5)); shade.append(len(rows))
            names = plain_name(t.name)
            shown = t.name if not names else {"en": names[0], "ar": names[1]}.get(ctx.lang, names[0])
            unit = f"  ({t.unit})" if t.unit else ""
            # English and Arabic never share a line: the printed name goes on its own line.
            label = shown + unit if shown.casefold() == t.name.strip().casefold() else f"{shown}\n{t.name}{unit}"
            rows.append([BText(label, 8, True, ctx.align()),
                         "", "", "", ""])
            for r in t.results:
                rows.append([ctx.date(r.date) if r.date else ctx.lab1("undated"), _vu(r.value, t.unit), flag_cell(ctx, r.flag),
                             r.reference_range, src_text(r.sources)])
        hdr = [ctx.lab("c_date"), ctx.lab("c_result"), ctx.lab("c_flag"), ctx.lab("c_range"), ctx.lab("c_src")]
        s += [heading(ctx, "all_results"), Spacer(0, 2), grid(ctx, hdr, rows, [34, 40, 32, 50, 24], spans, shade),
              Spacer(0, 6)]
    if a.medications:
        rows = [[ctx.cell(m.name, bold=m.confirmed), m.dosage, m.frequency, m.route, ctx.date(m.last_seen),
                 src_text(m.sources)] for m in a.medications]
        hdr = [ctx.lab("c_medicine"), ctx.lab("c_dose"), ctx.lab("c_freq"), ctx.lab("c_route"),
               ctx.lab("c_last_seen"), ctx.lab("c_src")]
        s += [heading(ctx, "all_medicines"), Spacer(0, 2), grid(ctx, hdr, rows, [52, 30, 34, 22, 26, 16]),
              Spacer(0, 6)]
    if a.vitals:
        rows = [[ctx.cell(v.name), _vu(v.value, v.unit), ctx.date(v.date), src_text(v.sources)] for v in a.vitals]
        hdr = [ctx.lab("c_vital"), ctx.lab("c_result"), ctx.lab("c_date"), ctx.lab("c_src")]
        s += [heading(ctx, "all_vitals"), Spacer(0, 2), grid(ctx, hdr, rows, [60, 50, 46, 24]), Spacer(0, 6)]
    if len(a.checks) > len(c.page1.checks):
        s += [heading(ctx, "all_checks"), Spacer(0, 2)] + \
            [BText(f"• {_check_text(ctx, ch)}", 8, False, "auto" if ctx.lang == "both" else ctx.align())
             for ch in a.checks] + [Spacer(0, 6)]
    if a.documents:
        lang = ctx.lang if ctx.lang != "both" else None
        rows = []
        for d in a.documents:
            en, ar = DOC_TYPES.get(d.document_type, DOC_TYPES["other"])
            typ = {"en": en, "ar": ar}.get(lang or "", f"{en}\n{ar}")
            how = None
            if d.channel:
                cen, car = CHANNELS[d.channel]
                how = {"en": cen, "ar": car}.get(lang or "", f"{cen}\n{car}")
            frm = "\n".join(x for x in (d.organization, how) if x) or None
            rows.append([f"[{d.n}]", ctx.date(d.date), typ, frm,
                         f"[{d.duplicate_of}]" if d.duplicate_of else None])
        hdr = [ctx.lab("c_src"), ctx.lab("c_date"), ctx.lab("c_type"), ctx.lab("c_from"), ctx.lab("c_same_as")]
        s += [heading(ctx, "documents"), Spacer(0, 2), grid(ctx, hdr, rows, [14, 30, 44, 72, 20])]
    return s


# ---------------- document ----------------


def _canvas_class(ctx: Ctx):
    footer = ctx.lab("footer")

    class NumberedCanvas(rl_canvas.Canvas):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self._saved: list[dict] = []

        def showPage(self):
            self._saved.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            n = len(self._saved)
            for st in self._saved:
                self.__dict__.update(st)
                self._footer(n)
                super().showPage()
            super().save()

        def _footer(self, n: int) -> None:
            self.setStrokeColor(LINE)
            self.setLineWidth(0.4)
            self.line(MARGIN, 13 * mm, PAGE[0] - MARGIN, 13 * mm)
            y = 9.5 * mm
            self.setFillColor(GREY)
            self.setFont(FONT, 6.5)
            pg = f"{self._pageNumber} / {n}"
            for i, line in enumerate(footer.split("\n")):
                rtl = _rtl_text(line)
                v = visual(line, rtl)
                if ctx.rtl:
                    self.drawRightString(PAGE[0] - MARGIN, y - i * 8, v)
                else:
                    self.drawString(MARGIN, y - i * 8, v)
            if ctx.rtl:
                self.drawString(MARGIN, y, pg)
            else:
                self.drawRightString(PAGE[0] - MARGIN, y, pg)

    return NumberedCanvas


def _doc(buf: io.BytesIO, ctx: Ctx) -> SimpleDocTemplate:
    bottom = 20 * mm if ctx.lang == "both" else 17 * mm
    return SimpleDocTemplate(buf, pagesize=PAGE, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=12 * mm,
                             bottomMargin=bottom, title="Visit brief", author="Patient", subject="Visit brief",
                             creator="Medical Records AI", invariant=1)


def _count_pages(story: list[Flowable], ctx: Ctx) -> int:
    buf = io.BytesIO()
    n = {"p": 0}

    def on_page(_c, _d):
        n["p"] += 1

    _doc(buf, ctx).build(story, onFirstPage=on_page, onLaterPages=on_page)
    return n["p"]


def fit_page1(c: BriefContent) -> BriefContent:
    """Move rows to the appendix (they are there anyway) until page 1 fits on one page."""
    ctx = Ctx(c.language, c.one_page)
    c = c.model_copy(deep=True)
    p1 = c.page1
    translated = any(x.translation for x in c.patient_text) or any(
        x is not None and x.translation for x in (c.allergies, c.conditions))
    # Rows first (they are in the appendix anyway), down to a useful minimum; then the translations of the
    # patient's text; then the remaining rows. The patient's own words and one point to check always stay.
    if c.one_page:
        return _fit_one_page(c, ctx, translated)
    floors = (3, 1, 1, 2)
    while _count_pages(page1(ctx, c), ctx) > 1:
        if not _drop_row(p1, *floors):
            if translated and not p1.translations_in_appendix:
                p1.translations_in_appendix = True
                floors = (0, 0, 1, 0)
            elif floors != (0, 0, 1, 0):
                floors = (0, 0, 1, 0)
            elif len(c.suggestions) > 2:  # last resort: the app shows every question; the page says how many
                c.suggestions.pop()
                p1.more_suggestions += 1
            elif sum(r.kind == "allergy" for r in p1.recorded) > 1:
                # last resort (draft D128): the patient's own words fill page 1; the bold count says so
                i = max(i for i, r in enumerate(p1.recorded) if r.kind == "allergy")
                p1.recorded.pop(i)
                p1.more_recorded_allergies += 1
            else:
                break  # cannot happen within the input limits (tested): page 1 would run over
    return c


def _fit_one_page(c: BriefContent, ctx: Ctx, translated: bool) -> BriefContent:
    """One-page brief: nothing goes to a printed appendix, so the results the doctor came for stay longest.
    Each step takes away one row; the first step that can act acts, then the page is measured again."""
    p1 = c.page1

    def pop(rows: list, floor: int, more: str | None = None) -> bool:
        if len(rows) <= floor:
            return False
        rows.pop()
        if more:
            setattr(p1, more, getattr(p1, more) + 1)
        return True

    def conditions() -> bool:
        if p1.recorded and p1.recorded[-1].kind == "condition":
            p1.recorded.pop()
            p1.more_recorded += 1
            return True
        return False

    def translations() -> bool:
        if translated and not p1.translations_in_appendix:
            p1.translations_in_appendix = True
            return True
        return False

    def allergy() -> bool:  # last resort (draft D128); the bold count says so
        if sum(r.kind == "allergy" for r in p1.recorded) <= 1:
            return False
        i = max(i for i, r in enumerate(p1.recorded) if r.kind == "allergy")
        p1.recorded.pop(i)
        p1.more_recorded_allergies += 1
        return True

    steps = [lambda: pop(p1.checks, 1), lambda: pop(p1.vitals, 2), lambda: pop(p1.unconfirmed_medications, 1,
             "more_unconfirmed"), lambda: pop(p1.tests, 5, "more_tests"), conditions, translations,
             lambda: pop(c.suggestions, 3, "more_suggestions"), lambda: pop(p1.vitals, 0),
             lambda: pop(p1.tests, 3, "more_tests"), lambda: pop(c.suggestions, 2, "more_suggestions"),
             lambda: pop(p1.tests, 2, "more_tests"), lambda: pop(p1.unconfirmed_medications, 0, "more_unconfirmed"),
             lambda: pop(p1.tests, 0, "more_tests"), allergy]
    while _count_pages(page1(ctx, c), ctx) > 1:
        if not any(step() for step in steps):
            break  # cannot happen within the input limits (tested): the page would run over
    return c


def _drop_row(p1, tests: int, meds: int, checks: int, vitals: int) -> bool:
    if len(p1.tests) > tests:
        p1.tests.pop()
        p1.more_tests += 1
    elif len(p1.unconfirmed_medications) > meds:
        p1.unconfirmed_medications.pop()
        p1.more_unconfirmed += 1
    elif len(p1.checks) > checks:
        p1.checks.pop()
    elif len(p1.vitals) > vitals:
        p1.vitals.pop()
    elif p1.recorded and p1.recorded[-1].kind == "condition":  # conditions; allergies only in fit_page1
        p1.recorded.pop()
        p1.more_recorded += 1
    else:
        return False
    return True


def render(c: BriefContent, font_regular: str = "", font_bold: str = "") -> tuple[bytes, int, BriefContent]:
    """Returns the PDF, its page count, and the content as placed (page 1 may move rows to the appendix)."""
    register_fonts(font_regular, font_bold)
    c = fit_page1(c)
    ctx = Ctx(c.language, c.one_page)
    buf = io.BytesIO()
    n = {"p": 0}

    def on_page(_c, _d):
        n["p"] += 1

    story = page1(ctx, c) if c.one_page else page1(ctx, c) + [PageBreak()] + appendix(ctx, c)
    _doc(buf, ctx).build(story, onFirstPage=on_page, onLaterPages=on_page, canvasmaker=_canvas_class(ctx))
    return buf.getvalue(), n["p"], c
