#!/usr/bin/env python3
"""One PDF comparing every model tested on real_data_for_test_v2: Gemini (through the service) and the Claude-plan
runs (Haiku / Sonnet / Opus, scored by tools/score_model_runs.py).

    uv run --no-project --with reportlab --with matplotlib python tools/compare_models_pdf.py
"""
from __future__ import annotations

import io
import json
from collections import defaultdict
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer  # noqa: E402

import results_pdf as R  # noqa: E402  (same styles, tiles, footer)

REPO = Path(__file__).resolve().parents[1]
SET = "real_data_for_test_v2"
OUT = REPO / "photos test by claude v2 - model comparison" / "Model comparison report v2.pdf"
MODELS = [  # name, log, colour (validated categorical slots 1-4 of the dataviz reference palette, light mode)
    ("Gemini 3.5 Flash-Lite", "_test_log.jsonl", "#257de0"),
    ("Claude Haiku", "_test_log_claude-haiku.jsonl", "#f47230"),
    ("Claude Sonnet", "_test_log_claude-sonnet.jsonl", "#00b894"),
    ("Claude Opus", "_test_log_claude-opus.jsonl", "#f2a600"),
]


def load(log: str) -> list[dict]:
    gc = json.loads((REPO / "json_results" / "_gemini_costs_v2.json").read_text()) if log == "_test_log.jsonl" \
        and (REPO / "json_results" / "_gemini_costs_v2.json").exists() else {}
    latest: dict[str, dict] = {}
    for line in (REPO / "json_results" / log).read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            if r.get("set") == SET:
                r["folder"] = R.FOLDER_LABEL.get(r.get("folder") or "", r.get("folder") or "")
                # Fair comparison: the handwriting flag is left out. In the v1 format the service does not ask
                # Gemini about handwriting, so only the Claude runs could ever raise it.
                r["review_reasons"] = [x for x in r["review_reasons"] if x != "handwriting_present"]
                r["needs_review"] = bool(r["review_reasons"])
                if gc:
                    r["cost_usd"] = gc.get(r["file"])
                latest[r["file"]] = r
    return list(latest.values())


def acc(rs: list[dict]) -> float | None:
    return R.avg([r["text_accuracy"] for r in rs if r["text_accuracy"] is not None])


def grouped_chart(data: dict[str, list[dict]], key: str, title: str, fn, unit: str, vmax=None) -> io.BytesIO:  # noqa: ANN001
    cats = sorted({r[key] for rs in data.values() for r in rs})
    vals = {m: [] for m in data}
    for m, rs in data.items():
        g = defaultdict(list)
        for r in rs:
            g[r[key]].append(r)
        vals[m] = [fn(g[c]) if g[c] else None for c in cats]
    if fn is acc:  # keep only groups that have a correct text to compare with
        keep = [i for i in range(len(cats)) if any(vals[m][i] is not None for m in data)]
        cats = [cats[i] for i in keep]
        vals = {m: [v[i] for i in keep] for m, v in vals.items()}
    plt.rcParams.update({"font.family": "Helvetica", "font.size": 9, "text.color": R.INK})
    fig, ax = plt.subplots(figsize=(10, 0.55 + 0.62 * len(cats) * 1.0 + 0.6), dpi=200)
    n = len(data)
    h = 0.8 / n
    y = np.arange(len(cats))[::-1]
    top = vmax or max([v or 0 for vs in vals.values() for v in vs] + [1]) * 1.15
    for i, (m, colour) in enumerate((m, c) for m, _, c in MODELS if m in data):
        ys = y + 0.4 - h * (i + 0.5)
        v = [x or 0 for x in vals[m]]
        ax.barh(ys, v, height=h * 0.86, color=colour, label=m, edgecolor="white", linewidth=0.8)
        for yy, x in zip(ys, vals[m]):
            if x is not None:
                ax.text(x + top * 0.008, yy, f"{x:.0f}{unit}" if unit == "%" else f"{x:.1f}{unit}", va="center",
                        fontsize=7, color=R.MUTED)
    ax.set_yticks(y, cats, fontsize=9)
    ax.set_xlim(0, top * 1.08)
    ax.set_title(title, loc="left", fontsize=11, fontweight="bold", pad=10)
    ax.grid(axis="x", color="#eceef3", linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#c9ccd6")
    ax.tick_params(axis="y", length=0)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=n, frameon=False, fontsize=9,
              handlelength=1.2)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor="white")
    plt.close(fig)
    buf.seek(0)
    return buf


REASONS = [("document_type_other", "Document type is “other” (not a lab report, prescription, radiology report "
             "or discharge summary)"),
           ("no_items_extracted", "Called a lab report or prescription, but no results were pulled out"),
           ("medication_missing_dosage_or_frequency", "A medicine without its dose or how often to take it"),
           ("lab_value_without_test_name", "A lab value without a test name"),
           ("text_layer_garbled_fallback_to_vision", "Broken PDF text, read from the image instead (service only)")]


def why_flags(data: dict[str, list[dict]], W: float) -> list:
    from collections import Counter
    S = R.S
    c = {m: Counter(x for r in rs for x in r["review_reasons"]) for m, rs in data.items()}
    types = {m: Counter(r["document_type"] for r in rs) for m, rs in data.items()}
    flagged = {m: sum(r["needs_review"] for r in rs) for m, rs in data.items()}
    short = {m: m.replace("Claude ", "").replace(" 3.5 Flash-Lite", "") for m in data}
    head = [""] + [short[m] for m in data]
    rows = [head, ["Documents flagged"] + [str(flagged[m]) for m in data]]
    rows += [[Paragraph(label, S["cell"])] + [str(c[m][k]) for m in data] for k, label in REASONS]
    rows += [[Paragraph("Labelled radiology report or discharge summary (never flagged)", S["cell"])]
             + [str(types[m]["radiology_report"] + types[m]["discharge_summary"]) for m in data]]
    t = R.table(rows, [W * 0.44] + [W * 0.14] * len(data))
    g, h, s_, o = (next((m for m in data if k in m), None) for k in ("Gemini", "Haiku", "Sonnet", "Opus"))
    out = [PageBreak(), Paragraph("Why some models are flagged more than others", S["h"]),
           Paragraph("A flag is not an error. It means “a person should check this before it is used”. Flags are "
                     "raised by fixed rules in code, never by the model. A document can have more than one reason. "
                     "The handwriting rule is left out here, because only the Claude runs could raise it.",
                     S["p"]), t, Spacer(1, 8)]
    notes = []
    if g:
        notes.append(f"<b>Gemini ({flagged[g]} flagged, the fewest):</b> it labels most clinical notes as radiology "
                     f"reports or discharge summaries ({types[g]['radiology_report'] + types[g]['discharge_summary']}"
                     f" documents), and those types are never flagged. It calls only {c[g]['document_type_other']} "
                     "documents “other”. It also never calls a document a lab report unless it finds results in "
                     "it, so the “nothing pulled out” rule never fires. Fewer flags here does not mean better "
                     "reading: it reads about as well as the others.")
    if h:
        notes.append(f"<b>Haiku ({flagged[h]} flagged, the most):</b> {c[h]['document_type_other']} documents "
                     f"“other”, plus the most lab reports or prescriptions with nothing pulled out "
                     f"({c[h]['no_items_extracted']}) and the most medicines without a dose "
                     f"({c[h]['medication_missing_dosage_or_frequency']}). It lists drug names even when the dose "
                     "is not printed, which the rules flag.")
    if s_:
        notes.append(f"<b>Sonnet ({flagged[s_]} flagged):</b> calls the most documents “other” "
                     f"({c[s_]['document_type_other']}); almost all its flags come from that. It has the fewest empty "
                     f"lab reports or prescriptions among the Claude models ({c[s_]['no_items_extracted']}).")
    if o:
        notes.append(f"<b>Opus ({flagged[o]} flagged):</b> in between: {c[o]['document_type_other']} “other”, "
                     f"{c[o]['no_items_extracted']} lab reports or prescriptions with nothing pulled out (often "
                     "pathology or imaging results with no table of values), and "
                     f"{c[o]['medication_missing_dosage_or_frequency']} medicines without a dose.")
    notes.append("<b>Bottom line:</b> the difference in flags comes mostly from how each model names the type of "
                 "document, not from how well it reads. The test files do not say which type is correct, so no "
                 "model can be called right or wrong on this yet. Giving the models one clear list of document "
                 "types with examples would make them agree, and make the flag counts comparable.")
    out += [Paragraph("•&nbsp; " + x, S["p"]) for x in notes]
    return out


def main() -> int:
    data = {m: load(log) for m, log, _ in MODELS if (REPO / "json_results" / log).exists()}
    W = A4[0] - 4 * cm
    S = R.S
    rows = [["Model", "Answered", "Text accuracy*", "Flagged", "Labs + meds found", "Egypt lab results**"]]
    best = max(data, key=lambda m: acc(data[m]) or 0)
    for m, rs in data.items():
        egypt = [r for r in rs if r["kind"].startswith("Real lab photo")]
        rows.append([m, f"{sum(r['ok'] for r in rs)}/{len(rs)}", f"{acc(rs):.1f}%",
                     f"{sum(r['needs_review'] for r in rs)}/{len(rs)}",
                     str(sum(r["labs"] + r["medications"] for r in rs)),
                     f"{R.avg([r['labs'] for r in egypt]):.1f} per report" if egypt else "—"])
    t = R.table(rows, [W * x for x in (.24, .12, .15, .12, .17, .20)])
    trows = [["Model", "Total time", "Time per file", "Cost per file", "Total cost (105 files)"]]
    for m, rs in data.items():
        secs = [r["seconds"] for r in rs if r["seconds"] is not None]
        costs = [r["cost_usd"] for r in rs if r.get("cost_usd") is not None]
        gem = m.startswith("Gemini")
        trows.append([m, f"{sum(secs) / 60:.1f} min" + ("" if gem else " ≈"),
                      f"{sum(secs) / len(secs):.1f} s" + ("" if gem else " ≈"),
                      f"${sum(costs) / len(costs):.4f}", f"${sum(costs):.2f}" + (" ($0 paid)" if gem else "")])
    tt = R.table(trows, [W * x for x in (.24, .16, .16, .2, .24)])

    hard = {}
    for m, rs in data.items():
        g = defaultdict(list)
        for r in rs:
            g[r["kind"]].append(r)
        hard[m] = {k: acc(v) for k, v in g.items()}
    mixed = {m: hard[m].get("Mixed (print + handwriting)") for m in data}
    failures = {m: [r["file"] for r in rs if not r["ok"]] for m, rs in data.items()}

    story = [
        Paragraph("Which AI model reads our documents best?", S["title"]),
        Paragraph(f"{date.today():%-d %B %Y} &nbsp;·&nbsp; Test set: {SET} (105 real documents) &nbsp;·&nbsp; "
                  f"{len(data)} models", S["sub"]),
        R.tiles([(f"{acc(data[m]):.1f}%", m) for m in data], W),
        Spacer(1, 4),
        Paragraph("Average text accuracy: how much of the correct text each model read.", S["small"]),
        Paragraph("Main findings", S["h"]),
    ]
    cost = {m: sum(r.get("cost_usd") or 0 for r in rs) for m, rs in data.items()}
    f = [
        f"<b>Most accurate reader:</b> {best} ({acc(data[best]):.1f}%). The gap between models is small "
        f"({min(acc(v) for v in data.values()):.1f}%–{max(acc(v) for v in data.values()):.1f}%): all four read "
        "clear, poor and rotated scans well.",
        "<b>Hardest case for every model:</b> mixed print + handwriting ("
        + ", ".join(f"{m.split()[-1]} {v:.0f}%" for m, v in mixed.items() if v is not None) + ").",
        "<b>Errors:</b> " + "; ".join(f"{m}: {len(v)}" + (f" ({', '.join(v)})" if v else "") for m, v in
                                      failures.items()) + ".",
        "<b>Not the same setup:</b> Gemini ran through the real service (it reads digital PDFs from their text "
        "layer, adds its own review checks, and its time is measured). The Claude models read every page as an "
        "image inside Claude Code with the same instructions and JSON format; their review flags use the same "
        "rules, applied afterwards, and their time is not comparable. Treat close numbers as a tie.",
        "<b>Cost (paid prices, estimated):</b> " + ", ".join(
            f"{m} ${sum(r.get('cost_usd') or 0 for r in rs):.2f}" for m, rs in data.items())
        + " for all 105 files. Haiku and Gemini cost almost nothing; the most expensive model costs about "
        + f"{max(cost.values()) / max(min(cost.values()), 1e-9):.0f}× the cheapest.",
    ]
    story += [Paragraph("•&nbsp; " + x, S["p"]) for x in f]
    story += [Paragraph("Side by side", S["h"]), t, Spacer(1, 4),
              Paragraph("* Only documents that come with their correct text. ** Average lab results pulled out of "
                        "each of the 5 Egyptian lab reports (no correct answer to compare with).", S["small"]),
              Paragraph("Time and cost", S["h"]), tt, Spacer(1, 4),
              Paragraph("Cost = estimated price per file at each provider's published paid prices (checked "
                        "2026-12-02/03): input (prompt + page images, or the PDF text) and output (the answer) × "
                        "price per token. Gemini 3.5 Flash-Lite: $0.30 / $2.50 per million tokens, 1,120 tokens per "
                        "page image. Nothing was actually paid: Gemini ran on the free key, Claude on the Claude "
                        "plan. Time: measured per file for Gemini; for Claude (≈) each worker's total time ÷ its "
                        "files.", S["small"])]
    story += why_flags(data, W)
    story += [PageBreak(), Paragraph("Text accuracy by difficulty", S["h"]),
              R.img(grouped_chart(data, "kind", "Text accuracy (%)", acc, "%", 100), W)]
    story += [PageBreak(), Paragraph("Text accuracy by folder", S["h"]),
              R.img(grouped_chart(data, "folder", "Text accuracy (%)", acc, "%", 100), W),
              Spacer(1, 10),
              R.img(grouped_chart(data, "folder", "Flagged for a person to check (%)",
                                  lambda rs: 100 * sum(r["needs_review"] for r in rs) / len(rs), "%", 100), W)]
    story += [PageBreak(), Paragraph("Results found per document, by folder", S["h"]),
              R.img(grouped_chart(data, "folder", "Lab tests + medicines found per document",
                                  lambda rs: R.avg([r["labs"] + r["medications"] for r in rs]), ""), W)]

    OUT.parent.mkdir(exist_ok=True)
    SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm,
                      bottomMargin=2 * cm, title="Model comparison", author="Ahmed Elmersawy").build(
        story, onFirstPage=R.footer, onLaterPages=R.footer)
    print(OUT.relative_to(REPO))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
