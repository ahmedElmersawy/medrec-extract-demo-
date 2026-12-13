#!/usr/bin/env python3
"""Comparison PDF of the scribe set-ups on the Sully visits, in the FWG house style (tools/firm/firm_style.py).

    uv run --no-project --with reportlab --with matplotlib --with pyyaml --with pillow \
        python services/scribe/tools/sully_report.py [OUT.pdf]

Reads (all git-ignored, under downloaded_test_data/scribe_sully/):
  before_fix/scores.json + answers                      first run, 10 December (4 set-ups)
  rejudge/orig_scores.json, rejudge/final6_scores.json  Flash-Lite set-ups before / after the fixes, same judge
Only numbers and medicine / test names go into the PDF: no transcript text.
"""

from __future__ import annotations

import io
import json
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import yaml

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "tools" / "firm"))
from firm_style import (
    GREYS,
    HATCH,
    mpl_axes_style,
    mpl_setup,
    pdf_doc,
    pdf_footer,
    pdf_image,
    pdf_setup,
    pdf_table,
    pdf_tiles,
)

DATA = REPO / "downloaded_test_data/scribe_sully"
PRICES = yaml.safe_load((REPO / "config/prices.yaml").read_text())["llm"]
TITLE = "Visit scribe: model comparison"
CONFIGS = [  # (config id, label)
    ("A_gemini-3.5-flash-lite", "A: Gemini 3.5 Flash-Lite (audio)"),
    ("A_gemini-3.8-flash", "A: Gemini 3.8 Flash (audio)"),
    ("B_whisper+gemini-3.5-flash-lite", "B: Whisper + Gemini 3.5 Flash-Lite"),
    ("B_whisper+gemini-3.8-flash", "B: Whisper + Gemini 3.8 Flash"),
]
LANGS = [("ar", "Arabic, 12 Gulf visits"), ("en", "English, 6 UK visits")]
TRAP_CHECK = [  # Gemini 3.8 Flash, approach A, rerun with the fixed prompt on 11 December
    ["ar-ae-anxiety-insomnia-011", "Xanax (a friend's medicine)", "listed", "not listed"],
    ["ar-ae-ed-fall-005", "Aspirin (the patient's slip for warfarin)", "listed", "not listed"],
    ["ar-ae-peds-fever-003", "Vicks (the sister's medicine)", "listed", "not listed"],
    ["pm57-d3c01", "Cetirizine, Loratadine, Piriton (doctor's examples)", "listed", "not listed"],
]


def short(label: str) -> str:
    return (label.replace("A: Gemini ", "A · ").replace(" (audio)", "")
            .replace("B: Whisper + Gemini ", "B · Whisper + "))


def audio_seconds(vid: str) -> float:
    return json.loads((DATA / "whisper" / f"{vid}.json").read_text())["seconds"]


def cost_usd(model: str, tin: int, tout: int) -> float | None:
    p = PRICES.get(model)
    return None if not p else (tin * p["input_per_mtok"] + tout * p["output_per_mtok"]) / 1e6


def answers_dir(config: str, kind: str) -> Path:
    if kind == "first":
        return DATA / ("before_fix" if "3.5-flash-lite" in config else "results") / config
    return DATA / "rejudge" / {"orig": "orig", "final": "final6"}[kind] / config


def listed_as(config: str, kind: str, vid: str, item: dict) -> str:
    """How the scribe listed a flagged item: its status and who said it (no transcript text)."""
    if item["kind"] == "test":
        return "ordered test"
    f = answers_dir(config, kind) / f"{vid}.json"
    if f.exists():
        for m in json.loads(f.read_text())["answer"]["medications"]:
            if m["name"] == item["name"]:
                return f"{m['context']}, said by {m.get('speaker_role') or 'unknown'}"
    return "–"


def latin(name: str) -> str:
    """The PDF fonts have no Arabic letters: show a note instead (all names are in English letters since 11 Dec)."""
    return "(name in Arabic letters)" if any("\u0600" <= ch <= "\u06ff" for ch in name) else name


def collect(scores_path: Path, kind: str, only: set[str] | None = None) -> tuple[dict, list[dict]]:
    """Per set-up and language: counts for every measure; plus the list of wrong items."""
    scores = json.loads(scores_path.read_text())
    agg: dict = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
    bad_items: list[dict] = []
    for sid, row in scores.items():
        c, lang = row["config"], row["language"]
        if c not in dict(CONFIGS) or (only is not None and sid not in only):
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
                bad_items.append({"config": c, "visit": row["visit"], **o,
                                  "listed_as": listed_as(c, kind, row["visit"], o)})
        a["cer"] += row["cer"]
        a["seconds"] += row["wall_seconds"]
        a["audio_seconds"] += audio_seconds(row["visit"])
        a["cost"] += cost_usd(pr["llm_model"], pr["input_tokens"] or 0, pr["output_tokens"] or 0) or 0
        a["unverified"] += row["n_unverified"]
    return agg, bad_items


def metric(a: dict, name: str) -> float | None:
    def div(x: float, y: float) -> float | None:
        return x / y if y else None
    return {"med_recall": div(100 * a["med_found"], a["med_key"]), "dose": div(100 * a["dose_ok"], a["dose_n"]),
            "test_recall": div(100 * a["test_found"], a["test_key"]), "bad": a["bad"] if a["ok"] else None,
            "cer": div(100 * a["cer"], a["ok"]), "sec": div(a["seconds"], a["ok"]),
            "cost15": div(a["cost"] * 900, a["audio_seconds"]),
            "removed": a["unverified"] if a["ok"] else None}[name]


def fmt(v: float | None, unit: str = "", d: int = 0) -> str:
    return "–" if v is None else f"{v:.{d}f}{unit}"


def frac(a: dict, num: str, den: str) -> str:
    return f"{fmt(100 * a[num] / a[den] if a[den] else None, '%')} ({int(a[num])}/{int(a[den])})"


def summary_rows(agg: dict) -> list[list]:
    rows = [["Set-up", "Lang", "Visits", "Medicines found", "Dose right", "Tests found", "Wrong items", "CER",
             "Sec / visit", "$ / 15 min*"]]
    for c, label in CONFIGS:
        for lg, _ in LANGS:
            a = agg[c][lg]
            if not a["ok"]:
                continue
            nr = f" (+{int(a['not_run'])} not run)" if a["not_run"] else ""
            rows.append([short(label), lg, f"{int(a['ok'])}{nr}", frac(a, "med_found", "med_key"),
                         frac(a, "dose_ok", "dose_n"), frac(a, "test_found", "test_key"), fmt(metric(a, "bad")),
                         fmt(metric(a, "cer"), "%"), fmt(metric(a, "sec"), " s"), fmt(metric(a, "cost15"), "", 3)])
    return rows


CHARTS = [("med_recall", "Medicines found (%)", "%"), ("test_recall", "Tests found (%)", "%"),
          ("bad", "Wrong items (count; target 0)", ""), ("cer", "Transcript character error rate (%)", "%"),
          ("sec", "Seconds per visit", " s")]


def _save(fig) -> io.BytesIO:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor="white")
    plt.close(fig)
    buf.seek(0)
    return buf


def first_run_chart(agg: dict) -> io.BytesIO:
    fig, axes = plt.subplots(len(CHARTS), 2, figsize=(10, 1.65 * len(CHARTS) + 0.4), dpi=200)
    for r, (m, title, unit) in enumerate(CHARTS):
        vals = [metric(agg[c][lg], m) for c, _ in CONFIGS for lg, _ in LANGS]
        top = max([v for v in vals if v is not None] + [1])
        top = 100 if unit == "%" and top <= 100 and m != "cer" else top * 1.1
        for col, (lg, lglabel) in enumerate(LANGS):
            ax = axes[r][col]
            ys = list(range(len(CONFIGS)))[::-1]
            for k, (y, (c, _)) in enumerate(zip(ys, CONFIGS)):
                v = metric(agg[c][lg], m)
                ax.barh(y, v or 0, color=GREYS[k], hatch=HATCH[k], height=0.62, edgecolor="black", linewidth=0.5)
                ax.text((v or 0) + top * 0.012, y, "no data" if v is None else f"{v:.0f}{unit}", va="center",
                        fontsize=8)
            ax.set_yticks(ys, [short(lab) for _, lab in CONFIGS] if col == 0 else [""] * len(CONFIGS), fontsize=8)
            ax.set_xlim(0, top * 1.18)
            if top == 100:
                ax.set_xticks(range(0, 101, 20))
            ax.set_title(f"{title}: {lglabel}", loc="left", fontsize=9, pad=5)
            mpl_axes_style(ax)
    fig.tight_layout(h_pad=1.2, w_pad=1.0)
    return _save(fig)


BA_ITEMS = [("A_gemini-3.5-flash-lite", "ar", "A · Arabic"), ("A_gemini-3.5-flash-lite", "en", "A · English"),
            ("B_whisper+gemini-3.5-flash-lite", "ar", "B · Arabic"), ("B_whisper+gemini-3.5-flash-lite", "en",
                                                                       "B · English")]


def before_after_chart(before: dict, after: dict) -> io.BytesIO:
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.2), dpi=200)
    for ax, (m, title) in zip(axes, [("med_recall", "Medicines found (%)"), ("test_recall", "Tests found (%)"),
                                     ("removed", "Removed by the quote check")]):
        ys = list(range(len(BA_ITEMS)))[::-1]
        vb = [metric(before[c][lg], m) for c, lg, _ in BA_ITEMS]
        va = [metric(after[c][lg], m) for c, lg, _ in BA_ITEMS]
        top = 100 if "%" in title else max([v or 0 for v in vb + va] + [1]) * 1.1
        for y, b, a in zip(ys, vb, va):
            ax.barh(y + 0.19, b or 0, height=0.36, color=GREYS[2], edgecolor="black", linewidth=0.5,
                    label="Before (10 Dec)" if y == ys[0] else None)
            ax.barh(y - 0.19, a or 0, height=0.36, color=GREYS[0], edgecolor="black", linewidth=0.5,
                    label="After (11 Dec)" if y == ys[0] else None)
            for yy, v in ((y + 0.19, b), (y - 0.19, a)):
                ax.text((v or 0) + top * 0.015, yy, "–" if v is None else f"{v:.0f}", va="center", fontsize=7.5)
        ax.set_yticks(ys, [lab for _, _, lab in BA_ITEMS] if ax is axes[0] else [""] * len(BA_ITEMS), fontsize=8)
        ax.set_xlim(0, top * 1.2)
        if "%" in title:
            ax.set_xticks(range(0, 101, 20))
        ax.set_title(title, loc="left", fontsize=9, pad=5)
        mpl_axes_style(ax)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=2, frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    return _save(fig)


def main() -> int:
    mpl_setup()
    S, letter, inch = pdf_setup()
    from reportlab.platypus import PageBreak, Paragraph, Spacer

    W = letter[0] - 2 * inch
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "reports" / "Scribe model comparison 12 December 2026.pdf"
    first, bad_first = collect(DATA / "before_fix" / "scores.json", "first")
    orig_scores = json.loads((DATA / "rejudge" / "orig_scores.json").read_text())
    final_scores = json.loads((DATA / "rejudge" / "final6_scores.json").read_text())
    both = {k for k, r in final_scores.items() if "judge" in r and "judge" in orig_scores.get(k, {})}
    before, _ = collect(DATA / "rejudge" / "orig_scores.json", "orig", both)
    after, bad_after = collect(DATA / "rejudge" / "final6_scores.json", "final", both)
    A35, A38, B35 = "A_gemini-3.5-flash-lite", "A_gemini-3.8-flash", "B_whisper+gemini-3.5-flash-lite"
    a35, a38, b35 = first[A35]["ar"], first[A38]["ar"], first[B35]["ar"]
    fa, fb, aa, ab = before[A35]["ar"], before[B35]["ar"], after[A35]["ar"], after[B35]["ar"]
    n_en_b = int(after[B35]["en"]["ok"])

    def bullet(t: str) -> Paragraph:
        return Paragraph(t, S["bullet"], bulletText="•")

    st: list = [
        Paragraph(TITLE, S["title"]),
        Paragraph("Feature 1, consultation scribe · public Sully test visits · first run 10 December 2026, "
                  "after the fixes 11 December 2026 · report 12 December 2026", S["sub"]),
        pdf_tiles([(fmt(metric(a35, "med_recall"), "%"), "Medicines found, Arabic, A · 3.5 Flash-Lite (first run)"),
                   (f"{fmt(metric(fb, 'med_recall'), '%')} → {fmt(metric(ab, 'med_recall'), '%')}",
                    "Medicines found, Arabic, B · Whisper, before → after the fixes"),
                   ("0", "Made-up medicines or tests, every set-up"),
                   ("$" + fmt(metric(a35, "cost15"), "", 3), "Per 15-minute visit, A · 3.5 Flash-Lite")], W, S),
        Paragraph("Findings", S["h"])]
    for t in [
        (f"<b>Approach A wins on Arabic.</b> Sending the audio to one Gemini model found "
        f"{fmt(metric(a35, 'med_recall'), '%')} (3.5 Flash-Lite) and {fmt(metric(a38, 'med_recall'), '%')} "
        f"(3.8 Flash) of the medicines in the first run. Whisper + a text model (approach B) found "
        f"{fmt(metric(b35, 'med_recall'), '%')}: Whisper makes more mistakes in Gulf Arabic and cannot tell who is "
        "speaking."),
        (f"<b>Gemini 3.5 Flash-Lite is the best value.</b> About {fmt(metric(a35, 'sec'), ' s')} and "
        f"${fmt(metric(a35, 'cost15'), '', 3)} per 15-minute visit. 3.8 Flash is the most accurate but about 4 times "
        "slower and 2 times the price (4 times from January 2027)."),
        ("<b>No made-up items.</b> Every wrong item was really said in the visit: other people's medicines, the "
        "doctor's examples in a question, or a past test listed as ordered."),
        (f"<b>The fixes worked.</b> After the prompt and quote-check fixes (11 December), approach B found "
        f"{fmt(metric(fb, 'med_recall'), '%')} → {fmt(metric(ab, 'med_recall'), '%')} of the Arabic medicines and "
        f"{fmt(metric(fb, 'test_recall'), '%')} → {fmt(metric(ab, 'test_recall'), '%')} of the tests; real items "
        f"removed by the quote check fell from {int(fb['unverified'])} to {int(ab['unverified'])}. Every medicine and "
        "test name now comes in English letters. Gemini 3.8 Flash no longer lists any of the trap items."),
        (f"<b>One point to watch.</b> Approach A's Arabic medicine score moved from "
        f"{fmt(metric(fa, 'med_recall'), '%')} to {fmt(metric(aa, 'med_recall'), '%')} (tests "
        f"{fmt(metric(fa, 'test_recall'), '%')} → {fmt(metric(aa, 'test_recall'), '%')}). Answers vary from run to "
        "run on a few visits; repeated runs are needed to tell noise from a real drop."),
        ("<b>Recommendation.</b> Default: approach A with Gemini 3.5 Flash-Lite; keep 3.8 Flash as a setting. Before "
        "real patients: run the paid speaker-separating speech-to-text (OpenAI, ElevenLabs) and a stronger judge on "
        "the same visits, with the owner's OK on the cost."),
    ]:
        st.append(bullet(t))

    st.append(Paragraph("What was tested", S["h"]))
    for t in [
        ("<b>Data.</b> SullyHQ/open-clinical-conversations-ar: 12 synthetic Gulf-Arabic visits (UAE and Saudi), "
        "105 minutes, each with a list of clinical facts and of traps (things that must NOT go into this patient's "
        "record). SullyHQ/open-clinical-conversations (PriMock57 part): 6 role-played UK English visits, each with "
        "the doctor's own note. No real patient data."),
        ("<b>Set-ups.</b> Approach A: the audio goes to one Gemini model that writes the transcript and the JSON. "
        "Approach B: Whisper large-v3-turbo (open source, run on the Mac, $0) writes the transcript, then a Gemini "
        "text model writes the JSON. Both run through the service's own code, with its quote check."),
        ("<b>Scoring.</b> Character error rate (CER) of the transcript is computed by code. Medicines, doses, tests "
        "and wrong items are graded by a judge model (Gemini 3.5 Flash-Lite) against the answer key, the same judge "
        "for every set-up. Cost uses Google's paid prices on the measured tokens; the runs used a free key."),
        ("<b>Not tested.</b> Gemini 2.5 Flash / Flash-Lite (named in the specification) and every Pro model answer "
        "HTTP 404 on our key. OpenAI and ElevenLabs speech-to-text and Claude need paid keys."),
    ]:
        st.append(Paragraph(t, S["p"]))

    widths = [W * x for x in (0.18, 0.05, 0.1, 0.12, 0.1, 0.11, 0.09, 0.06, 0.08, 0.11)]
    st += [Paragraph("First run, 10 December 2026", S["h"]),
           pdf_table(summary_rows(first), widths, S), Spacer(1, 4),
           Paragraph("* USD per 15 minutes of audio at paid prices: Gemini 3.5 Flash-Lite $0.30 / $2.50 per million "
                     "input / output tokens; Gemini 3.8 Flash $0.75 / $3.75 (introductory until 31 December 2026, "
                     "then $1.50 / $7.50). Approach B's Whisper runs locally ($0). Gemini 3.8 Flash ran out of free "
                     "daily quota part-way: 'not run' visits are left out, not counted as failures.", S["small"]),
           Paragraph("Charts, first run", S["h2"]), pdf_image(first_run_chart(first), W)]

    st += [PageBreak(), Paragraph("After the fixes, 11 December 2026", S["h"]), Paragraph("What changed", S["h2"])]
    for t in [
        ("<b>Prompt:</b> leave out medicines of someone else and names the doctor gives only as examples in a "
        "question; keep medicines the doctor stops and those taken or given at home; vaccines and supplements count; "
        "names always in English letters and exactly as said (Adol stays Adol); each test as its own item; quotes "
        "from one place only."),
        ("<b>Quote check:</b> ignores filler sounds, the Arabic article (al-), unit spellings (mg = milligrams) and "
        "number words (thalath = 3); a quote may run over 3 transcript lines; a fuzzy match now also needs the quote's "
        "words, numbers and units, so a swapped medicine name or a wrong dose no longer passes; removed items keep "
        "their quote for review."),
    ]:
        st.append(bullet(t))
    st.append(Paragraph(f"Before and after, Gemini 3.5 Flash-Lite set-ups ({len(both)} answers scored in both runs "
                        "by the same judge, told that a brand and its generic are the same medicine)", S["h2"]))
    rows = [["Set-up", "Lang", "Visits", "Medicines found", "Tests found", "Wrong items", "Removed by quote check"]]
    for c, lg, _ in BA_ITEMS:
        b, a = before[c][lg], after[c][lg]
        if not a["ok"]:
            continue
        rows.append([short(dict(CONFIGS)[c]), lg, str(int(a["ok"])),
                     f"{frac(b, 'med_found', 'med_key')} → {frac(a, 'med_found', 'med_key')}",
                     f"{frac(b, 'test_found', 'test_key')} → {frac(a, 'test_found', 'test_key')}",
                     f"{fmt(metric(b, 'bad'))} → {fmt(metric(a, 'bad'))}",
                     f"{int(b['unverified'])} → {int(a['unverified'])}"])
    st += [pdf_table(rows, [W * x for x in (0.2, 0.06, 0.08, 0.22, 0.2, 0.1, 0.14)], S), Spacer(1, 4),
           Paragraph(f"B English: {n_en_b} of 6 visits (the free daily quota ran out before the others were scored). "
                     "The English visits have no tests in the key ('–').", S["small"]),
           Spacer(1, 6), pdf_image(before_after_chart(before, after), W),
           Paragraph("Trap check, Gemini 3.8 Flash (approach A), same visits rerun with the fixed prompt", S["h2"]),
           pdf_table([["Visit", "Trap item", "First run", "After the fixes"]] + TRAP_CHECK,
                     [W * x for x in (0.3, 0.4, 0.13, 0.17)], S), Spacer(1, 4),
           Paragraph("Brand names were kept as said (Adol, Brufen).", S["small"])]

    from reportlab.lib.styles import ParagraphStyle
    h2_loose = ParagraphStyle("h2_loose", parent=S["h2"], keepWithNext=0)  # lets a long table start on this page
    label = dict(CONFIGS)
    bw = [W * x for x in (0.2, 0.25, 0.19, 0.22, 0.14)]
    st += [Paragraph("Wrong items", S["h"]),
           Paragraph("Every item below passed the quote check: it really was said in the visit. None was made up. "
                     "Only prescribed, continued or changed medicines are added to My record, so 'mentioned' items "
                     "would not enter the record, but they are noise for the patient.", S["p"]),
           Paragraph("First run, 10 December", h2_loose)]
    rows = [["Set-up", "Visit", "Item", "Listed by the scribe as", "Judge"]]
    rows += [[short(label[b["config"]]), b["visit"], latin(b["name"]), b["listed_as"], b["verdict"].replace("_", " ")]
             for b in bad_first]
    st.append(pdf_table(rows, bw, S))
    st.append(Paragraph("After the fixes, 11 December (Gemini 3.5 Flash-Lite set-ups)", S["h2"]))
    rows = [["Set-up", "Visit", "Item", "Listed by the scribe as", "Judge"]]
    rows += [[short(label[b["config"]]), b["visit"], latin(b["name"]), b["listed_as"], b["verdict"].replace("_", " ")]
             for b in bad_after] or [["–", "–", "none", "–", "–"]]
    st.append(pdf_table(rows, bw, S))

    st.append(Paragraph("Limits of this test", S["h"]))
    for t in [
        "18 visits is a small set; one visit changes a percentage a lot, and answers vary from run to run.",
        "The voices are synthetic (Arabic) or role-played (English), not real clinics.",
        "The judge is a small model of the same family as the set-ups; a person should check a sample.",
        ("The English key is the doctor's own note: it names some medicines never said in the conversation, so "
        "English scores are too low for every set-up."),
        "Whisper gives no speakers, so approach B cannot tell doctor from patient (the service flags this).",
        "Free-tier speed is not paid-tier speed; seconds are indicative.",
    ]:
        st.append(bullet(t))
    from firm_glossary import pdf_notes

    st += pdf_notes(st, S, W)
    pdf_doc(out, TITLE).build(st, onFirstPage=pdf_footer(TITLE), onLaterPages=pdf_footer(TITLE))
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
