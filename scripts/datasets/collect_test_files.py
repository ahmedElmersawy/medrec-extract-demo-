#!/usr/bin/env python3
"""Copy every document of the test plan into one folder to look at, sorted by category.

    .venv/bin/python scripts/datasets/collect_test_files.py

Reads downloaded_test_data/TEST_PLAN.csv and writes AI_test_files/ (git-ignored, rebuilt on every run):
  AI_test_files/<NN category>/<file>                  the document as the AI receives it
  AI_test_files/<NN category>/<file> (answer).json    its answer key (or the draft waiting for a person)
  AI_test_files/_holdout (kept out of testing)/...    the holdout, same layout
  AI_test_files/index.html                            one page with every file, its route and answer status
  AI_test_files/INDEX.csv                             the same as a table
"""
from __future__ import annotations

import csv
import html
import re
import shutil
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "AI_test_files"
NAMES = {
    "G01": "01 Lab report - English", "G02": "02 Lab report - Arabic or mixed", "G03": "03 Prescription - printed",
    "G04": "04 Prescription - handwritten", "G05": "05 Radiology report", "G06": "06 Discharge - notes - referral",
    "G07": "07 Vaccination - sick leave - forms", "G08": "08 Multi-page report", "G09": "09 Bad captures",
    "G10": "10 Not medical", "G11": "11 Specialty - pathology ECG glasses", "G12": "12 Medicine boxes",
    "G13": "13 Invoices - insurance", "BEH": "14 Behaviour tests (must work or must be refused)",
}
ANSWER = {"verified": "answer ready", "needs_check": "draft - needs your check", "text_only": "text ready, medicines not labelled",
          "expected_error": "must be refused"}
IMG = {".jpg", ".jpeg", ".png", ".webp"}


def main() -> int:
    plan = list(csv.DictReader(open(ROOT / "downloaded_test_data" / "TEST_PLAN.csv", encoding="utf-8")))
    if OUT.exists():
        shutil.rmtree(OUT)
    rows, seen = [], Counter()
    for r in plan:
        top = NAMES[r["group"]] if r["split"] == "dev" else f"_holdout (kept out of testing)/{NAMES[r['group']]}"
        d = OUT / top
        d.mkdir(parents=True, exist_ok=True)
        src = ROOT / r["file"]
        name = re.sub(r"[^\w.\- ()]+", "_", src.name)
        if (d / name).exists():  # same file name from two sources
            seen[name] += 1
            name = f"{Path(name).stem}_{seen[name]}{Path(name).suffix}"
        shutil.copyfile(src, d / name)
        ans = ""
        if r["truth"] and (ROOT / r["truth"]).is_file():
            ans = f"{name} (answer).json"
            shutil.copyfile(ROOT / r["truth"], d / ans)
        rows.append({"category": top, "file": name, "answer_file": ans, "route": r["route"], "origin": r["origin"],
                     "answer": ANSWER.get(r["answer"], r["answer"]), "held": r["held"], "source": r["source"],
                     "note": r["note"]})
    with open(OUT / "INDEX.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    parts = [("<!doctype html><meta charset='utf-8'><title>AI test files</title><style>body{font:14px -apple-system,"
             "sans-serif;margin:24px;color:#1d2329}h2{margin-top:32px}table{border-collapse:collapse;width:100%}"
             "td,th{border-bottom:1px solid #e3e7eb;padding:6px;text-align:left;vertical-align:top}"
             "img{max-width:160px;max-height:120px}.held{color:#b8321d}.muted{color:#5f6b76}</style>"),
             (f"<h1>AI test files</h1><p class='muted'>{sum('_holdout' not in r['category'] for r in rows)} files used "
             f"in testing, {sum('_holdout' in r['category'] for r in rows)} holdout files kept out. Click a name to "
             "open it; the answer is the .json next to it. <span class='held'>Held</span> = shows real names, not "
             "sent to any AI until cleared.</p>")]
    for cat in sorted({r["category"] for r in rows}):
        rs = [r for r in rows if r["category"] == cat]
        parts.append(f"<h2>{html.escape(cat)} ({len(rs)})</h2><table><tr><th>Preview</th><th>File</th><th>Arrives as"
                     "</th><th>Real?</th><th>Answer</th><th>Source</th></tr>")
        for r in rs:
            href = f"{cat}/{r['file']}"
            prev = f"<img loading=lazy src='{html.escape(href)}'>" if Path(r["file"]).suffix.lower() in IMG else ""
            link_ans = f" · <a href='{html.escape(cat)}/{html.escape(r['answer_file'])}'>answer</a>" if r["answer_file"] else ""
            held = " <span class='held'>held</span>" if r["held"] else ""
            parts.append(f"<tr><td>{prev}</td><td><a href='{html.escape(href)}'>{html.escape(r['file'])}</a>{link_ans}"
                         f"{held}</td><td>{r['route']}</td><td>{html.escape(r['origin'])}</td><td>{r['answer']}</td>"
                         f"<td class='muted'>{html.escape(r['source'])} {html.escape(r['note'])}</td></tr>")
        parts.append("</table>")
    (OUT / "index.html").write_text("\n".join(parts), encoding="utf-8")
    c = Counter(r["category"].split("/")[0] for r in rows)
    for k in sorted(c):
        print(f"{c[k]:4d}  {k}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
