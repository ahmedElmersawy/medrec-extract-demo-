"""Charts + dashboard from one evaluation run's trace (by file type first).

    make report RUN=<run_id>        (or: uv run python -m tools.report <run_id>;  no RUN = latest run)

Reads data/runs/<run_id>/trace.jsonl (+ calls.jsonl) and writes reports/charts/*.png and reports/dashboard.html.
The main comparison is by source_format; language, doc_type and handwritten are secondary tables.
Only aggregate numbers appear: the trace holds no document text or values.
"""

from __future__ import annotations

import html
import json
import statistics
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
RUNS = REPO / "data" / "runs"
OUT = REPO / "reports"
CHARTS = OUT / "charts"
# Validated categorical order (dataviz reference palette, light mode; contrast WARN -> values are labelled
# on every chart and repeated in the dashboard tables).
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]
INK, MUTED, GRID = "#1a1a1a", "#6b6b6b", "#e6e6e6"
STAGES = ["file_detection", "text_extraction", "render_image_prep", "llm_wait", "validation_review", "mapping"]
FORMAT_ORDER = ["native_pdf", "scanned_pdf", "photo", "heic", "docx", "image", "other"]


def latest_run() -> str:
    runs = sorted((p for p in RUNS.iterdir() if (p / "trace.jsonl").exists()), key=lambda p: p.stat().st_mtime)
    if not runs:
        sys.exit("no run with a trace.jsonl in data/runs/")
    return runs[-1].name


def load(run: str) -> list[dict]:
    return [json.loads(line) for line in (RUNS / run / "trace.jsonl").read_text(encoding="utf-8").splitlines()]


def pctl(xs: list[float], q: float) -> float:
    if not xs:
        return float("nan")
    xs = sorted(xs)
    return xs[min(len(xs) - 1, max(0, round(q * (len(xs) - 1))))]


def group(rows: list[dict], key: str) -> dict[str, dict]:
    g: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        g[str(r[key])].append(r)
    out = {}
    for k, rs in g.items():
        ok = [r for r in rs if r["valid_json"]]
        sc = [r["scores"] for r in rs if r["scored"] and r["scores"] and r["scores"]["ok"]]
        pages = sum(r["pages"] for r in ok)
        per_page = [r["latency_ms"] / max(1, r["pages"]) for r in ok]
        lt = sum(s["labs_truth"] for s in sc)
        mt = sum(s["meds_truth"] for s in sc)
        cost = sum(r["cost_usd"] or 0 for r in ok)
        tok_in = sum(r["tokens"]["input"] for r in ok)
        tok_out = sum(r["tokens"]["output"] for r in ok)
        expected_errors = sum(1 for r in rs if r["case"] == "negative")
        out[k] = {
            "docs": len(rs), "answered": len(ok), "pages": pages, "scored": len(sc),
            "silent": sum(s["silent_error"] for s in sc) / len(sc) if sc else None,
            "value_acc": sum(s["lab_value_ok"] for s in sc) / lt if lt else None,
            "name_acc": sum(s["lab_name_ok"] for s in sc) / lt if lt else None,
            "unit_acc": sum(s["lab_unit_ok"] for s in sc) / lt if lt else None,
            "range_acc": sum(s["lab_range_ok"] for s in sc) / lt if lt else None,
            "med_name_acc": sum(s["meds_matched"] for s in sc) / mt if mt else None,
            "dosage_acc": sum(s["med_dosage_ok"] for s in sc) / mt if mt else None,
            "freq_acc": sum(s["med_frequency_ok"] for s in sc) / mt if mt else None,
            "doctype_acc": (lambda xs: sum(xs) / len(xs) if xs else None)(
                [s["doc_type_ok"] for s in sc if s["doc_type_ok"] is not None]),
            "review_rate": sum(1 for r in ok if r["needs_review"]) / len(ok) if ok else None,
            "cer": (lambda xs: statistics.mean(xs) if xs else None)(
                [s["raw_text_cer"] for s in sc if s.get("raw_text_cer") is not None]),
            "valid_json": len(ok) / (len(rs) - expected_errors) if len(rs) - expected_errors else None,
            "errors": {e: sum(1 for r in rs if r["error_code"] == e) for e in {r["error_code"] for r in rs} if e},
            "p50": pctl(per_page, 0.5), "p95": pctl(per_page, 0.95), "per_page": per_page,
            "stages": {s: statistics.mean([r["timings_ms"].get(s, 0) for r in ok]) if ok else 0 for s in STAGES},
            "tok_in_pp": tok_in / pages if pages else None, "tok_out_pp": tok_out / pages if pages else None,
            "cost_pp": cost / pages if pages else None,
            "routes": {b: sum(1 for r in ok for x in r["routes"] if x["branch"] == b)
                       for b in ("pdf_text", "docx_text", "vision", "skipped")},
            "unpriced": sorted({m for r in rs for m in r["unpriced_models"]}),
        }
    return out


def order(keys) -> list[str]:  # noqa: ANN001
    return sorted(keys, key=lambda k: (FORMAT_ORDER.index(k) if k in FORMAT_ORDER else 99, k))


def style(ax, title: str, xlabel: str = "") -> None:  # noqa: ANN001
    ax.set_title(title, loc="left", fontsize=12, color=INK, pad=10)
    ax.set_xlabel(xlabel, color=MUTED, fontsize=9)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9, length=0)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def hbar(stats: dict, metric: str, title: str, fname: str, pct: bool = True, fmt: str = "{:.1%}") -> None:
    keys = [k for k in order(stats) if stats[k][metric] is not None]
    if not keys:
        return
    vals = [stats[k][metric] for k in keys]
    fig, ax = plt.subplots(figsize=(7.2, 0.42 * len(keys) + 1.1), dpi=150)
    ax.barh(keys, vals, color=SERIES[0], height=0.55)
    ax.invert_yaxis()
    top = max(vals) or 1
    for i, v in enumerate(vals):
        ax.text(v + top * 0.01, i, fmt.format(v), va="center", fontsize=9, color=INK)
    if pct:
        ax.set_xlim(0, max(1.0, top * 1.15))
        ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    else:
        ax.set_xlim(0, top * 1.25)
    style(ax, title)
    fig.tight_layout()
    fig.savefig(CHARTS / fname)
    plt.close(fig)


def charts(stats: dict) -> list[tuple[str, str]]:
    CHARTS.mkdir(parents=True, exist_ok=True)
    made = []
    hbar(stats, "silent", "Silent-error rate (wrong value, not flagged) — lower is better", "silent_error_rate.png")
    made.append(("silent_error_rate.png", "Silent-error rate by file type"))
    keys = [k for k in order(stats) if stats[k]["per_page"]]
    if keys:  # time per page, box plot
        fig, ax = plt.subplots(figsize=(7.2, 0.5 * len(keys) + 1.2), dpi=150)
        ax.boxplot([[x / 1000 for x in stats[k]["per_page"]] for k in keys], orientation="horizontal", tick_labels=keys,
                   widths=0.5, patch_artist=True, showfliers=True,
                   boxprops={"facecolor": "#cce3fd", "edgecolor": SERIES[0]}, medianprops={"color": INK},
                   whiskerprops={"color": MUTED}, capprops={"color": MUTED},
                   flierprops={"marker": "o", "markersize": 3, "markerfacecolor": MUTED, "markeredgecolor": "none"})
        ax.invert_yaxis()
        for i, k in enumerate(keys, start=1):
            ax.text(ax.get_xlim()[1], i, f"p50 {stats[k]['p50'] / 1000:.1f}s · p95 {stats[k]['p95'] / 1000:.1f}s",
                    va="center", ha="right", fontsize=8, color=MUTED)
        style(ax, "Time per page (seconds)")
        fig.tight_layout()
        fig.savefig(CHARTS / "time_per_page.png")
        plt.close(fig)
        made.append(("time_per_page.png", "Time per page (box plot, p50/p95)"))
        # time split by stage (stacked, mean ms per document)
        fig, ax = plt.subplots(figsize=(7.2, 0.5 * len(keys) + 1.6), dpi=150)
        left = [0.0] * len(keys)
        for i, s in enumerate(STAGES):
            vals = [stats[k]["stages"][s] / 1000 for k in keys]
            ax.barh(keys, vals, left=left, color=SERIES[i], height=0.55, label=s.replace("_", " "),
                    edgecolor="white", linewidth=1)
            left = [a + b for a, b in zip(left, vals)]
        ax.invert_yaxis()
        for i, v in enumerate(left):
            ax.text(v, i, f" {v:.1f}s" if v >= 1 else f" {v:.2f}s", va="center", fontsize=9, color=INK)
        ax.set_xlim(0, max(left) * 1.18 or 1)
        style(ax, "Time per document, split by stage (seconds, mean)")
        ax.legend(ncol=3, fontsize=8, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12))
        fig.tight_layout()
        fig.savefig(CHARTS / "time_by_stage.png")
        plt.close(fig)
        made.append(("time_by_stage.png", "Where the time goes"))
    hbar(stats, "tok_in_pp", "Input tokens per page", "input_tokens_per_page.png", pct=False, fmt="{:,.0f}")
    hbar(stats, "tok_out_pp", "Output tokens per page (incl. thinking)", "output_tokens_per_page.png", pct=False,
         fmt="{:,.0f}")
    hbar(stats, "cost_pp", "Cost per page (USD, priced models only)", "cost_per_page.png", pct=False, fmt="${:.4f}")
    made += [("input_tokens_per_page.png", "Input tokens per page"), ("output_tokens_per_page.png", "Output tokens per page"),
             ("cost_per_page.png", "Cost per page")]
    fields = [("name_acc", "test name"), ("value_acc", "value"), ("unit_acc", "unit"), ("range_acc", "range"),
              ("med_name_acc", "med name"), ("dosage_acc", "dosage"), ("freq_acc", "frequency"),
              ("doctype_acc", "doc type")]
    keys = order(stats)
    grid = [[stats[k][f] for f, _ in fields] for k in keys]
    if any(v is not None for row in grid for v in row):  # per-field accuracy heatmap (one hue)
        fig, ax = plt.subplots(figsize=(7.6, 0.45 * len(keys) + 1.4), dpi=150)
        data = [[(v if v is not None else float("nan")) for v in row] for row in grid]
        ax.imshow(data, cmap="Blues", vmin=0.5, vmax=1.0, aspect="auto")
        ax.set_xticks(range(len(fields)), [n for _, n in fields], fontsize=8, color=MUTED)
        ax.set_yticks(range(len(keys)), keys, fontsize=9, color=MUTED)
        for i, row in enumerate(grid):
            for j, v in enumerate(row):
                ax.text(j, i, "—" if v is None else f"{v:.0%}", ha="center", va="center", fontsize=8,
                        color="white" if (v or 0) > 0.85 else INK)
        ax.set_title("Per-field accuracy by file type", loc="left", fontsize=12, color=INK, pad=10)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.tick_params(length=0)
        fig.tight_layout()
        fig.savefig(CHARTS / "field_accuracy.png")
        plt.close(fig)
        made.append(("field_accuracy.png", "Per-field accuracy"))
    hbar(stats, "review_rate", "Review rate (flagged for a human)", "review_rate.png")
    made.append(("review_rate.png", "Review rate"))
    keys = [k for k in order(stats) if sum(stats[k]["routes"].values())]
    if keys:  # route mix
        fig, ax = plt.subplots(figsize=(7.2, 0.5 * len(keys) + 1.6), dpi=150)
        left = [0.0] * len(keys)
        for i, (b, name) in enumerate([("pdf_text", "PDF text"), ("docx_text", "Word text"), ("vision", "image (vision)"),
                                       ("skipped", "blank (skipped)")]):
            tot = [sum(stats[k]["routes"].values()) for k in keys]
            vals = [stats[k]["routes"][b] / t for k, t in zip(keys, tot)]
            ax.barh(keys, vals, left=left, color=SERIES[i], height=0.55, label=name, edgecolor="white", linewidth=1)
            left = [a + v for a, v in zip(left, vals)]
        ax.invert_yaxis()
        ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
        style(ax, "How pages were read (share of pages)")
        ax.legend(ncol=4, fontsize=8, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12))
        fig.tight_layout()
        fig.savefig(CHARTS / "route_mix.png")
        plt.close(fig)
        made.append(("route_mix.png", "Route mix"))
    errs = {k: sum(stats[k]["errors"].values()) / stats[k]["docs"] for k in stats}
    for k in stats:
        stats[k]["error_rate"] = errs[k]
    hbar(stats, "error_rate", "Errors (share of documents; negatives expected to error)", "errors.png")
    made.append(("errors.png", "Errors"))
    return made


def fmt(v, kind: str = "pct") -> str:  # noqa: ANN001
    if v is None or v != v:
        return "—"
    return {"pct": f"{v:.1%}", "s": f"{v / 1000:.1f}", "n": f"{v:,.0f}", "usd": f"${v:.4f}",
            "k": f"${v * 1000:.2f}"}[kind]


def table(stats: dict, key_label: str) -> str:
    head = ["docs", "pages", "<b>silent errors</b>", "value acc.", "doc type acc.", "review rate", "valid JSON",
            "p50 s/page", "p95 s/page", "tokens in/page", "tokens out/page", "USD/page", "USD per 1,000 pages",
            "raw-text CER"]
    rows = []
    for k in order(stats):
        s = stats[k]
        cells = [s["docs"], s["pages"], f"<b>{fmt(s['silent'])}</b>", fmt(s["value_acc"]), fmt(s["doctype_acc"]),
                 fmt(s["review_rate"]), fmt(s["valid_json"]), fmt(s["p50"], "s"), fmt(s["p95"], "s"),
                 fmt(s["tok_in_pp"], "n"), fmt(s["tok_out_pp"], "n"), fmt(s["cost_pp"], "usd"), fmt(s["cost_pp"], "k"),
                 "—" if s["cer"] is None else f"{s['cer']:.3f}"]
        rows.append("<tr><th>" + html.escape(k) + "</th>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    return (f"<table><thead><tr><th>{key_label}</th>" + "".join(f"<th>{h}</th>" for h in head) +
            "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>")


def dashboard(run: str, rows: list[dict], made: list[tuple[str, str]]) -> None:
    by_fmt = group(rows, "source_format")
    allg = group([dict(r, _all="all") for r in rows], "_all")["all"]
    mock = all(m in ("mock",) for r in rows for m in r["models_answered"]) if rows else True
    models = sorted({m for r in rows for m in r["models_answered"]})
    unpriced = sorted({m for r in rows for m in r["unpriced_models"]})
    banner = ("<p class='mock'>MOCK RUN — the provider answered from the answer keys. These numbers test the "
              "pipeline, they are NOT model results.</p>" if mock else "")
    note = (f"<p class='note'>Models without a price in config/prices.yaml (cost shows $0): {', '.join(unpriced)}</p>"
            if unpriced else "")
    secondary = "".join(f"<h2>By {k.replace('_', ' ')}</h2>{table(group(rows, k), k)}"
                        for k in ("language", "doc_type", "handwritten"))
    figs = "".join(f"<figure><img src='charts/{f}' alt='{html.escape(t)}'><figcaption>{html.escape(t)}</figcaption></figure>"
                   for f, t in made if (CHARTS / f).exists())
    page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Evaluation dashboard</title><style>
body{{font:15px/1.5 -apple-system,"Segoe UI",Inter,Arial,sans-serif;color:#1a1a1a;margin:0;background:#fff}}
main{{max-width:1180px;margin:0 auto;padding:28px 20px}}h1{{font-size:28px;margin:0 0 4px}}h2{{font-size:19px;margin:28px 0 8px}}
.meta,.note,figcaption{{color:#6b6b6b;font-size:13px}}.mock{{background:#fdf0dc;color:#7a4a00;padding:10px 14px;border-radius:8px}}
.hero{{display:flex;gap:28px;flex-wrap:wrap;margin:16px 0}}.hero div{{min-width:150px}}.hero b{{display:block;font-size:34px;line-height:1.1}}
.hero span{{color:#6b6b6b;font-size:13px}}.scroll{{overflow-x:auto}}table{{border-collapse:collapse;font-size:13px;width:100%}}
th,td{{padding:6px 8px;border-bottom:1px solid #e6e6e6;text-align:right;white-space:nowrap}}th:first-child{{text-align:left}}
thead th{{background:#f5f5f5;font-weight:600}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,520px),1fr));gap:18px}}
figure{{margin:0}}img{{width:100%;height:auto;border:1px solid #eee;border-radius:8px}}</style></head><body><main>
<h1>Evaluation dashboard: by file type</h1>
<p class="meta">Run <code>{html.escape(run)}</code> · {len(rows)} documents · models: {html.escape(', '.join(models)) or '—'} ·
generated {datetime.now().strftime('%Y-%m-%d %H:%M')}</p>{banner}
<div class="hero"><div><b>{fmt(allg['silent'])}</b><span>silent-error rate ({allg['scored']} scored docs)</span></div>
<div><b>{fmt(allg['value_acc'])}</b><span>lab value accuracy</span></div><div><b>{fmt(allg['valid_json'])}</b><span>valid JSON</span></div>
<div><b>{fmt(allg['p50'], 's')} s</b><span>median time per page</span></div><div><b>{fmt(allg['cost_pp'], 'k')}</b><span>per 1,000 pages</span></div></div>
<h2>By file type</h2><div class="scroll">{table(by_fmt, "source format")}</div>{note}
<h2>Charts</h2><div class="grid">{figs}</div>
<div class="scroll">{secondary}</div>
<p class="note">Silent error = a wrong or invented value in a document that was not flagged for review. Scored = documents
with verified truth that covers labs/medications. Time = wall time inside the service per document ÷ pages.</p>
</main></body></html>"""
    (OUT / "dashboard.html").write_text(page, encoding="utf-8")


def main(argv: list[str]) -> int:
    run = argv[0] if argv else latest_run()
    rows = load(run)
    made = charts(group(rows, "source_format"))
    dashboard(run, rows, made)
    print(f"run {run}: {len(rows)} documents -> reports/dashboard.html + {len(made)} charts in reports/charts/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
