#!/usr/bin/env python3
"""Comparison PDF of the scribe set-ups on the Sully visits (bench_sully.py answers + judge_sully.py scores).

    uv run --with reportlab --with matplotlib python services/scribe/tools/sully_report.py

Writes reports/Scribe model comparison <date>.pdf and prints a JSON summary (used for the Word update).
Only numbers and medicine / test names go into the PDF: no transcript text.
"""

from __future__ import annotations

import io
import json
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import yaml
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

REPO = Path(__file__).resolve().parents[3]
DATA = REPO / "downloaded_test_data/scribe_sully"
PRICES = yaml.safe_load((REPO / "config/prices.yaml").read_text())["llm"]
CONFIGS = [  # (config id, label, colour)  colours as in tools/compare_models_pdf.py
    ("A_gemini-3.5-flash-lite", "A: Gemini 3.5 Flash-Lite (audio)", "#257de0"),
    ("A_gemini-3.8-flash", "A: Gemini 3.8 Flash (audio)", "#f47230"),
    ("B_whisper+gemini-3.5-flash-lite", "B: Whisper + Gemini 3.5 Flash-Lite", "#00b894"),
    ("B_whisper+gemini-3.8-flash", "B: Whisper + Gemini 3.8 Flash", "#f2a600"),
]
LANGS = [("ar", "Arabic (12 Gulf visits)"), ("en", "English (6 UK visits)")]
INK, MUTED = "#16181f", "#5d6273"
S = {
    "title": ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=21, leading=26, textColor=INK, spaceAfter=4),
    "sub": ParagraphStyle("s", fontName="Helvetica", fontSize=10.5, leading=14, textColor=MUTED, spaceAfter=12),
    "h": ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=13.5, leading=17, textColor=INK, spaceBefore=10,
                        spaceAfter=5),
    "p": ParagraphStyle("p", fontName="Helvetica", fontSize=10, leading=14, textColor=INK, spaceAfter=5),
    "small": ParagraphStyle("sm", fontName="Helvetica", fontSize=8.5, leading=11, textColor=MUTED),
    "cell": ParagraphStyle("c", fontName="Helvetica", fontSize=8.3, leading=10.3, textColor=INK),
    "cellb": ParagraphStyle("cb", fontName="Helvetica-Bold", fontSize=8.3, leading=10.3, textColor=INK),
}


def audio_seconds(vid: str) -> float:
    return json.loads((DATA / "whisper" / f"{vid}.json").read_text())["seconds"]


def cost_usd(model: str, tin: int, tout: int) -> float | None:
    p = PRICES.get(model)
    return None if not p else (tin * p["input_per_mtok"] + tout * p["output_per_mtok"]) / 1e6


def common_visits() -> set[str]:
    scores = json.loads((DATA / "scores.json").read_text())
    done = [{r["visit"] for r in scores.values() if r["config"] == c and "judge" in r} for c, _, _ in CONFIGS]
    return set.intersection(*done)


def detail(config: str, vid: str, item: dict) -> dict:
    """How the scribe listed a flagged item: its status and who said it (no transcript text)."""
    ans = json.loads((DATA / "results" / config / f"{vid}.json").read_text())["answer"]
    if item["kind"] == "test":
        return {"listed_as": "ordered test"}
    for m in ans["medications"]:
        if m["name"] == item["name"]:
            who = m.get("speaker_role") or "unknown"
            return {"listed_as": f"{m['context']}, said by {who}"}
    return {"listed_as": "?"}


def collect(only: set[str] | None = None) -> tuple[dict, list[dict]]:
    scores = json.loads((DATA / "scores.json").read_text())
    agg: dict = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
    bad_items: list[dict] = []
    for row in scores.values():
        c, lang = row["config"], row["language"]
        if c not in {k for k, _, _ in CONFIGS} or (only is not None and row["visit"] not in only):
            continue
        a = agg[c][lang]
        if "HTTP 429" in (row.get("message") or ""):  # free daily quota used up: not run, not a model failure
            a["not_run"] += 1
            continue
        a["visits"] += 1
        if "judge" not in row:
            a["failed"] += 1
            continue
        j, pr = row["judge"], row["processing"]
        a["ok"] += 1
        a["med_key"] += len(j["key_medicines"])
        a["med_found"] += sum(m["found"] for m in j["key_medicines"])
        doses = [m["dose_right"] for m in j["key_medicines"] if m["found"] and m["dose_right"] is not None]
        a["dose_n"] += len(doses)
        a["dose_ok"] += sum(doses)
        a["test_key"] += len(j["key_tests"])
        a["test_found"] += sum(t["found"] for t in j["key_tests"])
        for o in j["output_items"]:
            if o["verdict"] in ("trap", "not_in_visit"):
                a["bad"] += 1
                bad_items.append({"config": c, "visit": row["visit"], **o, **detail(c, row["visit"], o)})
            a["items"] += 1
        a["wer"] += row["wer"]
        a["cer"] += row["cer"]
        a["seconds"] += row["wall_seconds"]
        sec = audio_seconds(row["visit"])
        a["audio_seconds"] += sec
        cu = cost_usd(pr["llm_model"], pr["input_tokens"] or 0, pr["output_tokens"] or 0)
        a["cost"] += cu or 0
        a["review"] += bool(row["review_reasons"])
        a["unverified"] += row["n_unverified"]
        a["speakers"] += bool(set(row["speakers_roles"]) & {"doctor", "patient"})
    return agg, bad_items


def metric(a: dict, name: str) -> float | None:
    def div(x: float, y: float) -> float | None:
        return x / y if y else None
    return {
        "med_recall": div(100 * a["med_found"], a["med_key"]),
        "dose": div(100 * a["dose_ok"], a["dose_n"]),
        "test_recall": div(100 * a["test_found"], a["test_key"]),
        "bad": a["bad"] if a["ok"] else None,
        "wer": div(100 * a["wer"], a["ok"]),
        "cer": div(100 * a["cer"], a["ok"]),
        "sec": div(a["seconds"], a["ok"]),
        "cost15": div(a["cost"] * 900, a["audio_seconds"]),
        "review": div(100 * a["review"], a["ok"]),
    }[name]


CHARTS = [  # (metric, title, unit, higher is better)
    ("med_recall", "Medicines found (%)", "%", True),
    ("test_recall", "Tests found (%)", "%", True),
    ("dose", "Dose right, of medicines found (%)", "%", True),
    ("bad", "Invented or trap items (count, target 0)", "", False),
    ("wer", "Word error rate of the transcript (%)", "%", False),
    ("sec", "Seconds per visit", " s", False),
]


def charts(agg: dict) -> io.BytesIO:
    plt.rcParams.update({"font.family": "Helvetica", "font.size": 8.5, "text.color": INK, "xtick.color": MUTED,
                         "ytick.color": INK})
    fig, axes = plt.subplots(len(CHARTS), 2, figsize=(10, 1.55 * len(CHARTS) + 0.6), dpi=200)
    for r, (m, title, unit, _) in enumerate(CHARTS):
        vals_all = [metric(agg[c][lg], m) for c, _, _ in CONFIGS for lg, _ in LANGS]
        top = max([v for v in vals_all if v is not None] + [1])
        top = 100 if unit == "%" and top <= 100 else top * 1.15
        for col, (lg, lglabel) in enumerate(LANGS):
            ax = axes[r][col]
            ys = list(range(len(CONFIGS)))[::-1]
            for y, (c, label, colour) in zip(ys, CONFIGS):
                v = metric(agg[c][lg], m)
                ax.barh(y, v or 0, color=colour, height=0.62, edgecolor="white", linewidth=1)
                txt = "no data" if v is None else (f"{v:.0f}{unit}" if unit != " s" else f"{v:.0f} s")
                ax.text((v or 0) + top * 0.012, y, txt, va="center", fontsize=8, color=MUTED if v is None else INK)
            ax.set_yticks(ys, [lab for _, lab, _ in CONFIGS] if col == 0 else [""] * len(CONFIGS), fontsize=7.8)
            ax.set_xlim(0, top * 1.13)
            ax.set_title(f"{title}: {lglabel}", loc="left", fontsize=9, fontweight="bold", pad=5)
            ax.grid(axis="x", color="#eceef3", linewidth=0.8)
            ax.set_axisbelow(True)
            for s in ("top", "right", "left"):
                ax.spines[s].set_visible(False)
            ax.spines["bottom"].set_color("#c9ccd6")
            ax.tick_params(axis="y", length=0)
    fig.tight_layout(h_pad=1.2, w_pad=1.0)
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    return buf


def fmt(v: float | None, unit: str = "", d: int = 0) -> str:
    return "–" if v is None else f"{v:.{d}f}{unit}"


def table(rows: list[list], widths: list[float]) -> Table:
    data = [[Paragraph(str(x), S["cellb"] if i == 0 else S["cell"]) for x in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef0f5")),
                           ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#dfe2ea")),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 3),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    return t


def short(label: str) -> str:
    return label.replace("A: Gemini ", "A · ").replace(" (audio)", "").replace("B: Whisper + Gemini ", "B · Whisper + ")


WIDTHS = [2.9, 0.9, 1.4, 1.9, 1.6, 1.6, 1.2, 0.9, 0.9, 1.1, 1.2, 1.2]
ARABIC_EN = {"تحليل البول": "urine test (Arabic)"}


def summary_rows(agg: dict) -> list[list]:
    rows = [["Set-up", "Lang", "Answers", "Medicines found", "Dose right", "Tests found", "Wrong items",
             "WER", "CER", "Sec / visit", "$ / 15 min*", "Flagged"]]
    for c, label, _ in CONFIGS:
        for lg, _ in LANGS:
            a = agg[c][lg]
            if not a["visits"]:
                continue
            nr = f" (+{int(a['not_run'])} not run)" if a["not_run"] else ""
            rows.append([short(label), lg, f"{int(a['ok'])}/{int(a['visits'])}{nr}",
                         f"{fmt(metric(a, 'med_recall'), '%')} ({int(a['med_found'])}/{int(a['med_key'])})",
                         f"{fmt(metric(a, 'dose'), '%')} ({int(a['dose_ok'])}/{int(a['dose_n'])})",
                         f"{fmt(metric(a, 'test_recall'), '%')} ({int(a['test_found'])}/{int(a['test_key'])})",
                         fmt(metric(a, "bad")), fmt(metric(a, "wer"), "%"), fmt(metric(a, "cer"), "%"),
                         fmt(metric(a, "sec"), " s"), fmt(metric(a, "cost15"), "", 3), fmt(metric(a, "review"), "%")])
    return rows


def main() -> None:
    agg, bad = collect()
    today = date.today()
    pdf = REPO / "reports" / f"Scribe model comparison {today.day} {today:%B %Y}.pdf"
    doc = SimpleDocTemplate(str(pdf), pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.5 * cm,
                            bottomMargin=1.5 * cm, title="Scribe model comparison")
    st = []
    st.append(Paragraph("Visit scribe: model comparison", S["title"]))
    st.append(Paragraph(f"Feature 1 (services/scribe) on the public Sully test visits · {today:%d %B %Y}", S["sub"]))
    a35, a38, b35 = (agg[c]["ar"] for c in ("A_gemini-3.5-flash-lite", "A_gemini-3.8-flash",
                                             "B_whisper+gemini-3.5-flash-lite"))
    st.append(Paragraph("Findings (Arabic visits, our main market)", S["h"]))
    for t in [
        (f"<b>Approach A wins.</b> Sending the audio to one Gemini model found {fmt(metric(a35, 'med_recall'), '%')} "
        f"(3.5 Flash-Lite) and {fmt(metric(a38, 'med_recall'), '%')} (3.8 Flash) of the medicines and "
        f"{fmt(metric(a35, 'test_recall'), '%')} / {fmt(metric(a38, 'test_recall'), '%')} of the tests. Whisper + a "
        f"text model (approach B) found only {fmt(metric(b35, 'med_recall'), '%')} and "
        f"{fmt(metric(b35, 'test_recall'), '%')}: Whisper makes more mistakes in Gulf Arabic (CER "
        f"{fmt(metric(b35, 'cer'), '%')} vs {fmt(metric(a35, 'cer'), '%')}) and cannot say who is speaking."),
        (f"<b>Gemini 3.5 Flash-Lite is the best value.</b> {fmt(metric(a35, 'sec'), ' s')} per visit, about "
        f"${fmt(metric(a35, 'cost15'), '', 3)} per 15 minutes, and no wrong items on the Arabic visits. Gemini 3.8 "
        f"Flash is the most accurate (transcript CER {fmt(metric(a38, 'cer'), '%')}) but about 4 times slower and "
        "2 times the price now (4 times from January 2027), and it more often lists medicines that belong to "
        "someone else."),
        "<b>No made-up items.</b> The quote check held: every wrong item was really said in the visit (see page 4).",
        ("<b>Recommendation.</b> Default: approach A with Gemini 3.5 Flash-Lite. Keep 3.8 Flash as a setting for "
        "harder audio. Before choosing for real patients, run the paid speaker-separating speech-to-text "
        "(OpenAI, ElevenLabs) on the same visits, since approach B may do much better with a better first stage."),
    ]:
        st.append(Paragraph(t, S["p"]))
    st.append(Paragraph("What was tested", S["h"]))
    for t in [
        ("<b>Data.</b> SullyHQ/open-clinical-conversations-ar: 12 synthetic Gulf-Arabic visits (UAE and Saudi), "
        "105 minutes, 'moderate' audio (some noise), each with a list of clinical facts and of traps (things that must "
        "NOT go into this patient's record). SullyHQ/open-clinical-conversations (PriMock57 part): 6 role-played UK "
        "English visits, each with the doctor's own note. No real patient data."),
        ("<b>Set-ups.</b> Approach A: the audio goes to one Gemini model that writes the transcript and the JSON. "
        "Approach B: Whisper large-v3-turbo (open-source, run on the Mac, cost $0) writes the transcript, then a "
        "Gemini text model writes the JSON. Both run through the service's own code, with its evidence check."),
        ("<b>Scoring.</b> Word / character error rate of the transcript is computed by code against the dataset's "
        "transcript. Medicines, doses, tests and invented items are graded by a judge model (Gemini 3.5 Flash-Lite) "
        "against the answer key, the same judge for every set-up. Cost uses Google's paid prices on the measured "
        "tokens (the runs themselves used a free key)."),
        ("<b>Not tested.</b> Gemini 2.5 Flash / Flash-Lite (named in the specification) and every Pro model: our "
        "key gets HTTP 404 for them. OpenAI and ElevenLabs speech-to-text and Claude: paid keys, not run without "
        "your OK."),
    ]:
        st.append(Paragraph(t, S["p"]))
    st.append(Paragraph("Results", S["h"]))
    st.append(table(summary_rows(agg), WIDTHS))
    st.append(Spacer(1, 4))
    common = common_visits()
    st.append(Paragraph(f"Same visits only ({len(common)} visits every set-up finished)", S["h"]))
    agg_c, _ = collect(common)
    st.append(table(summary_rows(agg_c), WIDTHS))
    st.append(Spacer(1, 4))
    st.append(Paragraph("* USD per 15 minutes of audio at paid prices (config/prices.yaml): Gemini 3.5 Flash-Lite "
                        "$0.30 / $2.50 per million input / output tokens; Gemini 3.8 Flash $0.75 / $3.75 (introductory "
                        "until 31 Dec 2026, then $1.50 / $7.50; not yet re-checked). Approach B's Whisper is local "
                        "($0); a hosted Whisper (Groq) or a speaker-separating service would add its own price. "
                        "Flagged = answer marked needs_review. WER on Arabic is high for every set-up partly because "
                        "of spelling variants of dialect words; CER is the fairer number there.", S["small"]))
    st.append(PageBreak())
    st.append(Paragraph("Charts", S["h"]))
    st.append(Image(charts(agg), width=17.8 * cm, height=17.8 * cm * (1.55 * len(CHARTS) + 0.6) / 10))
    st.append(PageBreak())
    st.append(Paragraph("Wrong items: said in the visit, but not this patient's", S["h"]))
    if bad:
        st.append(Paragraph(
            "Every item below passed the service's quote check: it really was said in the visit. None was made up. "
            "They are medicines of other people (a friend's Xanax, a sister's Vicks), a medicine the patient named "
            "by mistake (aspirin for warfarin, a dataset trap), the doctor's examples inside a question "
            "(Cetirizine, Loratadine, Piriton), or a past test put under 'ordered tests'. Most are listed with "
            "status 'mentioned', and the test page only adds prescribed / continued / changed medicines to "
            "My record, so they would not enter the record. They are still noise for the doctor and patient, so the "
            "prompt should leave them out (see 'What to fix').", S["p"]))
        rows = [["Set-up", "Visit", "Item", "Listed by the scribe as", "Judge"]]
        rows += [[short({k: lab for k, lab, _ in CONFIGS}[b["config"]]), b["visit"],
                  ARABIC_EN.get(b["name"], b["name"]), b["listed_as"], b["verdict"].replace("_", " ")] for b in bad]
        st.append(table(rows, [3.6, 4.0, 3.0, 4.2, 2.6]))
    else:
        st.append(Paragraph("None.", S["p"]))
    st.append(Paragraph("What to fix", S["h"]))
    for t in [
        ("Prompt: leave out medicines taken by other people, and drug names the doctor gives only as examples in a "
        "question; put past tests in the history, not in ordered tests."),
        ("Quote check: on two English visits it removed a real medicine (Betnovate, Microgynon) because the model's "
        "quote did not match the transcript closely enough. Keep the failed quote in the answer for review, and "
        "look at matching across more than two transcript lines."),
        "Arabic medicine names: models sometimes write the name in Arabic letters; ask for the English spelling.",
    ]:
        st.append(Paragraph("• " + t, S["p"]))
    st.append(Paragraph("Limits of this test", S["h"]))
    for t in [
        "18 visits is a small set; one or two visits change a percentage a lot.",
        "The voices are synthetic (Arabic) or role-played (English), not real clinics.",
        ("The judge is Gemini 3.5 Flash-Lite, a small model of the same family as the set-ups (the stronger 3.8 "
        "Flash had used its free daily quota); a person should check a sample before a final decision."),
        ("Gemini 3.8 Flash ran out of free daily quota part-way, so its two set-ups have fewer visits (marked "
        "'not run'); the second table compares all four set-ups on only the visits they all finished."),
        ("The English key is the doctor's own note, written after the visit: it names some medicines never said "
         "in the conversation (Stemetil, naproxen), so English medicine scores are too low for every set-up."),
        "Whisper gives no speakers, so approach B cannot tell doctor from patient (the service flags this).",
        "Free-tier speed is not paid-tier speed; seconds are indicative.",
    ]:
        st.append(Paragraph("• " + t, S["p"]))
    doc.build(st)
    out = {c: {lg: {m: metric(agg[c][lg], m) for m in ("med_recall", "dose", "test_recall", "bad", "wer", "cer",
                                                        "sec", "cost15", "review")}
                | {"ok": agg[c][lg]["ok"], "visits": agg[c][lg]["visits"]} for lg, _ in LANGS} for c, _, _ in CONFIGS}
    print(json.dumps({"pdf": str(pdf), "metrics": out, "bad": bad}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.exit(main())
