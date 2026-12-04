#!/usr/bin/env python3
"""Make a simple PDF of the tester's results (the same numbers as http://localhost:8080/compare), and gather the
files Claude tested, each with its JSON answer, into "photos test by claude/".

    uv run --no-project --with reportlab --with matplotlib python tools/results_pdf.py                 # first set
    uv run --no-project --with reportlab --with matplotlib python tools/results_pdf.py --set real_data_for_test_v2

Reads json_results/_test_log.jsonl (the latest test of each file). The output folder is git-ignored: it holds
eval-only documents.
"""
from __future__ import annotations

import argparse
import io
import json
import shutil
from collections import defaultdict
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_LEFT  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer,  # noqa: E402
                                Table, TableStyle)

REPO = Path(__file__).resolve().parents[1]
LOG = REPO / "json_results" / "_test_log.jsonl"
MODEL = "Google Gemini 3.5 Flash-Lite (through the service)"
RESULTS = REPO / "json_results"
OWN = "Your own upload"
HELD = ("egypt_labs__real_lab_reports", "egypt_labs_jpg")  # real patients: never sent unless cleared
FOLDER_LABEL = {"02_pdf_native_text": "Digital PDF (text inside)", "03_pdf_scanned_image_only": "Scanned PDF (image only)",
                "04_image_jpg_scan": "JPG scan", "05_image_heic_iphone": "iPhone HEIC photo",
                "06_real_arab_region": "Real Arab-region documents",
                "07_real_handwritten_prescriptions_yours": "Your handwritten prescriptions"}
# set by main(): the test set, its folder, and where the PDF + copies go
SET, REAL, OUT, PDF = "real_data_for_test", REPO / "real_data_for_test", REPO / "photos test by claude", Path()

INK, MUTED, LINE, BAR = "#16181f", "#5d6273", "#dfe2ea", "#3b4fd8"
GREEN, AMBER, RED = colors.HexColor("#18794e"), colors.HexColor("#9a5b00"), colors.HexColor("#b42318")

S = {
    "title": ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=22, leading=27, textColor=INK, spaceAfter=4),
    "sub": ParagraphStyle("s", fontName="Helvetica", fontSize=11, leading=15, textColor=MUTED, spaceAfter=14),
    "h": ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=14, leading=18, textColor=INK, spaceBefore=12,
                        spaceAfter=6),
    "p": ParagraphStyle("p", fontName="Helvetica", fontSize=10.5, leading=15, textColor=INK, alignment=TA_LEFT,
                        spaceAfter=6),
    "small": ParagraphStyle("sm", fontName="Helvetica", fontSize=8.5, leading=11, textColor=MUTED),
    "cell": ParagraphStyle("c", fontName="Helvetica", fontSize=8.5, leading=10.5, textColor=INK),
    "tile_n": ParagraphStyle("tn", fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=INK),
    "tile_l": ParagraphStyle("tl", fontName="Helvetica", fontSize=9, leading=11, textColor=MUTED),
}


def load() -> list[dict]:
    """Latest test of each file of this set (the first set also shows the files you uploaded by hand)."""
    latest: dict[str, dict] = {}
    for line in LOG.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            r.setdefault("set", "own uploads" if r["kind"] == OWN else "real_data_for_test")
            r["folder"] = FOLDER_LABEL.get(r.get("folder") or "", r.get("folder") or "")
            if MODEL.startswith("Google"):  # estimated paid-tier price (the run itself used the free key)
                r.setdefault("cost_usd", GEMINI_COSTS().get(r["file"]) if r["set"] == SET else None)
            if r["set"] == SET or (SET == "real_data_for_test" and r["set"] == "own uploads"):
                latest[r["file"]] = r
    return list(latest.values())


def GEMINI_COSTS() -> dict:  # noqa: N802
    f = REPO / "json_results" / "_gemini_costs_v2.json"
    return json.loads(f.read_text()) if f.exists() and SET == "real_data_for_test_v2" else {}


def avg(xs: list[float]) -> float | None:
    return sum(xs) / len(xs) if xs else None


METRICS = [  # (title, unit, max, fn(rows) -> value)
    ("Text accuracy (%)", "%", 100,
     lambda rs: avg([r["text_accuracy"] for r in rs if r["text_accuracy"] is not None])),
    ("Flagged for review (%)", "%", 100, lambda rs: 100 * sum(r["needs_review"] for r in rs) / len(rs)),
    ("Average time per file (seconds)", " s", None,
     lambda rs: avg([r["seconds"] for r in rs if r["seconds"] is not None])),
    ("Results found per file (labs + medicines)", "", None,
     lambda rs: avg([r["labs"] + r["medications"] for r in rs if r["ok"]])),
]


def grouped(rows: list[dict], key: str) -> list[tuple[str, list[dict]]]:
    g: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        g[r[key]].append(r)
    return sorted(g.items())


def charts_png(groups: list[tuple[str, list[dict]]]) -> io.BytesIO:
    plt.rcParams.update({"font.family": "Helvetica", "font.size": 9, "text.color": INK, "axes.labelcolor": INK,
                         "xtick.color": MUTED, "ytick.color": INK})
    fig, axes = plt.subplots(2, 2, figsize=(10, 2.2 + 0.62 * len(groups)), dpi=200)
    names = [f"{k}  (n={len(rs)})" for k, rs in groups]
    for ax, (title, unit, vmax, fn) in zip(axes.flat, METRICS):
        vals = [fn(rs) for _, rs in groups]
        top = vmax or max([v or 0 for v in vals] + [1]) * 1.2
        y = range(len(groups))[::-1]
        ax.barh(list(y), [v or 0 for v in vals], color=BAR, height=0.55)
        for yi, v in zip(y, vals):
            txt = "no data" if v is None else (f"{v:.0f}{unit}" if unit == "%" else f"{v:.1f}{unit}")
            ax.text((v or 0) + top * 0.015, yi, txt, va="center", fontsize=8.5, color=MUTED if v is None else INK)
        ax.set_yticks(list(y), names, fontsize=8.5)
        ax.set_xlim(0, top * 1.12)
        ax.set_title(title, loc="left", fontsize=10.5, fontweight="bold", pad=8)
        ax.grid(axis="x", color="#eceef3", linewidth=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.spines["bottom"].set_color("#c9ccd6")
        ax.tick_params(axis="y", length=0)
    fig.tight_layout(w_pad=3, h_pad=2.5)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor="white")
    plt.close(fig)
    buf.seek(0)
    return buf


def img(buf: io.BytesIO, width: float) -> Image:
    im = Image(buf)
    im.drawHeight = width * im.imageHeight / im.imageWidth
    im.drawWidth = width
    return im


def table(data: list[list], widths: list[float], header_bg: str = "#f3f4f8") -> Table:
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8.5), ("FONT", (0, 1), (-1, -1), "Helvetica", 8.5),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(header_bg)),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor(LINE)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return t


def tiles(items: list[tuple[str, str]], width: float) -> Table:
    cells = [[Paragraph(n, S["tile_n"]), Paragraph(lbl, S["tile_l"])] for n, lbl in items]
    t = Table([[c for c in cells]], colWidths=[width / len(items)] * len(items))
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor(LINE)),
                           ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor(LINE)),
                           ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8f9fc")),
                           ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10)]))
    return t


def footer(canvas, doc) -> None:  # noqa: ANN001
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor(MUTED))
    canvas.drawString(2 * cm, 1.2 * cm, "Medical records extraction, test results")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {doc.page}")
    canvas.restoreState()


def build_pdf(rows: list[dict]) -> None:
    W = A4[0] - 4 * cm
    mine = [r for r in rows if r["kind"] != OWN]
    acc = [r["text_accuracy"] for r in mine if r["text_accuracy"] is not None]
    by_kind = grouped(rows, "kind")
    by_type = grouped(rows, "file_type")
    by_folder = grouped(rows, "folder") if any(r["folder"] for r in rows) else []
    ok = sum(r["ok"] for r in rows)
    rev = sum(r["needs_review"] for r in rows)
    kinds_acc = sorted(((k, avg([r["text_accuracy"] for r in rs if r["text_accuracy"] is not None]))
                        for k, rs in by_kind), key=lambda x: -(x[1] or -1))
    best = [f"{k} ({v:.0f}%)" for k, v in kinds_acc if v is not None][:3]
    worst = [f"{k} ({v:.0f}%)" for k, v in kinds_acc if v is not None][-3:][::-1]
    errors = [r for r in rows if not r["ok"]]
    empty_labs = [r for r in rows if r["ok"] and r["labs"] + r["medications"] == 0 and r["document_type"] in
                  ("laboratory_report", "prescription")]

    story = [
        Paragraph("Test results: reading medical documents with AI", S["title"]),
        Paragraph(f"{date.today():%-d %B %Y} &nbsp;·&nbsp; Test set: {SET} &nbsp;·&nbsp; AI model: {MODEL} &nbsp;·&nbsp; {len(rows)} documents tested", S["sub"]),
        tiles([(str(len(rows)), "documents tested"), (f"{ok} of {len(rows)}", "worked (no error)"),
               (f"{avg(acc):.0f}%" if acc else "—", "average text accuracy*"),
               (f"{rev} of {len(rows)}", "flagged for a person to check")], W),
        Spacer(1, 4),
        Paragraph("* Only for the documents that come with their correct text (scans, iPhone photos, Arabic pages).",
                  S["small"]),
        Spacer(1, 6),
        Paragraph(time_cost_line(rows), S["p"]),
        Paragraph("Main findings", S["h"]),
    ]
    findings = [
        f"<b>Best read:</b> {', '.join(best)}.",
        f"<b>Hardest:</b> {', '.join(worst)}. These need the most work.",
        f"<b>Errors:</b> {len(errors)} file(s) failed: "
        + (", ".join(f"{r['file']} ({r['error_code'] or r['http_status']})" for r in errors) or "none") + ".",
        "<b>The safety check works:</b> when the AI is unsure or finds nothing, the service flags the file for a "
        f"person to check ({rev} of {len(rows)} files) instead of returning a quiet, wrong answer.",
    ]
    if empty_labs:
        findings.append(f"<b>To fix:</b> {len(empty_labs)} lab report(s) or prescription(s) were read but no "
                        "results were pulled out of them (they were flagged for review).")
    small = sum(len(rs) < 5 for _, rs in by_kind)
    note = ("most groups have fewer than 5 files, so these are early signs, not final numbers. "
            if small > len(by_kind) / 2 else f"{small} of {len(by_kind)} groups have fewer than 5 files: read those "
            "as early signs. ")
    tested = {r["file"] for r in rows}
    held = [p for p in REAL.rglob("*") if p.parent.name in HELD and p.suffix.lower() in (".jpg", ".png", ".pdf")
            and p.name not in tested]
    if held:
        note += f"The {len(held)} Egyptian lab reports were left out on purpose: they show real patients."
    findings.append("<b>Note:</b> " + note)
    story += [Paragraph("•&nbsp; " + f, S["p"]) for f in findings]

    summary = [["Difficulty", "Files", "Worked", "Text accuracy", "Flagged", "Avg time", "Cost / file"]]
    for k, rs in by_kind:
        a = avg([r["text_accuracy"] for r in rs if r["text_accuracy"] is not None])
        summary.append([k, len(rs), f"{sum(r['ok'] for r in rs)}/{len(rs)}", "—" if a is None else f"{a:.0f}%",
                        f"{sum(r['needs_review'] for r in rs)}/{len(rs)}",
                        fmt_s(avg([r['seconds'] for r in rs if r['seconds'] is not None])),
                        fmt_cost(avg([r["cost_usd"] for r in rs if r.get("cost_usd") is not None]))])
    story += [KeepTogether([Paragraph("Results at a glance", S["h"]),
                            table(summary, [W * x for x in (.33, .08, .1, .14, .1, .12, .13)])])]
    story += [PageBreak(), Paragraph("Results by difficulty", S["h"]),
              Paragraph("Each bar is one kind of document. n = number of files tested.", S["small"]), Spacer(1, 6),
              img(charts_png(by_kind), W)]

    story += [PageBreak(), Paragraph("Results by file type", S["h"]),
              Paragraph("The same numbers grouped by file format.", S["small"]), Spacer(1, 6),
              img(charts_png(by_type), W)]
    if by_folder:
        story += [PageBreak(), Paragraph("Results by folder", S["h"]),
                  Paragraph("The same numbers grouped by the folders of the test set.", S["small"]), Spacer(1, 6),
                  img(charts_png(by_folder), W)]

    story += [PageBreak(), Paragraph("Every tested file", S["h"]),
              Paragraph("Accuracy = share of the correct text the AI read (— = the dataset has no correct text). "
                        f"The files and their JSON answers are in the folder “{OUT.name}”.", S["small"]),
              Spacer(1, 6)]
    data = [["File", "Difficulty", "Type", "Result", "Accuracy", "Time", "Cost", "Labs", "Meds"]]
    styles = []
    for i, r in enumerate(sorted(rows, key=lambda r: (r["kind"], r["file"])), start=1):
        res = "worked" if r["ok"] else "failed"
        if r["ok"] and r["needs_review"]:
            res = "check needed"
        styles.append(("TEXTCOLOR", (3, i), (3, i), GREEN if res == "worked" else AMBER if r["ok"] else RED))
        data.append([Paragraph(r["file"], S["cell"]), Paragraph(r["kind"], S["cell"]), r["file_type"], res,
                     "—" if r["text_accuracy"] is None else f"{r['text_accuracy']:.0f}%", fmt_s(r["seconds"], 0),
                     fmt_cost(r.get("cost_usd")), r["labs"], r["medications"]])
    t = table(data, [W * x for x in (.25, .19, .07, .13, .09, .07, .09, .055, .055)])
    t.setStyle(TableStyle(styles))
    story.append(t)

    story += [Spacer(1, 14), Paragraph("How to read this report", S["h"])]
    story += [Paragraph("•&nbsp; " + x, S["p"]) for x in (
        "<b>Text accuracy</b>: how much of the document's text the AI read correctly (100% = perfect).",
        "<b>Flagged for review</b>: the service was not sure, so a person must check the result before it is used.",
        "<b>Results found</b>: number of lab tests and medicines pulled out of the document.",
        *(["<b>Your own upload</b>: files tested by hand on the tester page, not from the test folder."]
          if any(r["kind"] == OWN for r in rows) else []),
        "The live version with hover details is the Compare page of the tester (http://localhost:8080/compare).")]

    OUT.mkdir(exist_ok=True)
    SimpleDocTemplate(str(PDF), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm,
                      bottomMargin=2 * cm, title="Test results report", author="Ahmed Elmersawy").build(
        story, onFirstPage=footer, onLaterPages=footer)


def fmt_cost(v: float | None) -> str:
    if v is None:
        return "—"
    return f"${v:.4f}" if v < 0.01 else f"${v:.3f}"


def time_cost_line(rows: list[dict]) -> str:
    secs = [r["seconds"] for r in rows if r["seconds"] is not None]
    costs = [r["cost_usd"] for r in rows if r.get("cost_usd") is not None]
    approx = "" if MODEL.startswith("Google") else " (approximate: each worker's time ÷ its files)"
    t = (f"<b>Time:</b> {sum(secs) / 60:.1f} minutes in total, {sum(secs) / len(secs):.1f} s per file on average"
         f"{approx}." if secs else "<b>Time:</b> not measured.")
    if costs and MODEL.startswith("Google"):
        c = (f" <b>Cost:</b> $0, it ran on the free Gemini key. At paid prices it would be about ${sum(costs):.2f} "
             f"in total, ${sum(costs) / len(costs):.4f} per file (estimate).")
    elif costs:
        c = (f" <b>Cost:</b> about ${sum(costs):.2f} in total, ${sum(costs) / len(costs):.4f} per file on average "
             "(estimated API price; this test ran on the Claude plan, not billed per file).")
    elif MODEL.startswith("Google"):
        c = " <b>Cost:</b> $0, it ran on the free Gemini key."
    else:
        c = ""
    return t + c


def fmt_s(v: float | None, nd: int = 1) -> str:
    return "—" if v is None else f"{v:.{nd}f} s"


def gather(rows: list[dict]) -> int:
    """Copy each file Claude tested (from the test set) + its JSON answer, one folder per difficulty."""
    n = 0
    for r in rows:
        if r["kind"] == OWN:
            continue
        src = next((p for p in REAL.rglob("*") if p.name == r["file"]), None)
        if src is None:
            continue
        d = OUT / r["kind"].replace("/", "-")
        d.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, d / src.name)
        js = RESULTS / f"{src.stem}.json"
        if js.exists():
            shutil.copy2(js, d / f"{src.stem} (AI result).json")
        n += 1
    return n


def main() -> int:
    global SET, REAL, OUT, PDF, LOG, RESULTS, MODEL
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="real_data_for_test", help="test set folder, e.g. real_data_for_test_v2")
    ap.add_argument("--model", help="a Claude-plan run: haiku, sonnet or opus (default: the service's Gemini run)")
    args = ap.parse_args()
    SET = Path(args.set).name
    if args.model:
        LOG = REPO / "json_results" / f"_test_log_claude-{args.model}.jsonl"
        RESULTS = REPO / "json_results_claude" / args.model
        MODEL = f"Claude {args.model.capitalize()} (Claude plan; time per file approximate)"
    REAL = REPO / SET
    suffix = SET.removeprefix("real_data_for_test").replace("_", " ")  # "", " v2"
    if args.model:
        suffix += f" - {args.model.capitalize()}"
    elif SET != "real_data_for_test":
        suffix += " - Gemini"  # the service run (Gemini), next to the "- Haiku/Sonnet/Opus" folders
    OUT = REPO / f"photos test by claude{suffix}"
    PDF = OUT / f"Test results report{suffix}.pdf"
    rows = load()
    if not rows:
        raise SystemExit(f"No test results for {SET} yet: test it on http://localhost:8080/compare first.")
    if OUT.exists():
        shutil.rmtree(OUT)
    n = gather(rows)
    build_pdf(rows)
    print(f"{PDF.relative_to(REPO)}  +  {n} tested files with their JSON in '{OUT.name}/'")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
