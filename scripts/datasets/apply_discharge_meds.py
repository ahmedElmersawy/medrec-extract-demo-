"""Put the discharge-summary medicine answers into the test-set answer files, and write a page to check them.

Source of the answers: downloaded_test_data/labelling_discharge/medicines.json (kept outside test_set_v3,
which build_test_set_v3.py deletes and rebuilds; that script calls apply() at its end).

  medications_status = "verified"     when medicines.json has checked_by set (a person checked them)
                       "needs_check"  otherwise (drafted from the typed source text)

Every drafted name / dosage / frequency must occur in the document's raw_text (case and spacing ignored),
or the script stops: a drafted value that is not printed would be an invented answer.
Writes downloaded_test_data/labelling_discharge/CHECK.html (source text beside the drafted list).

    .venv/bin/python scripts/datasets/apply_discharge_meds.py
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DL = ROOT / "downloaded_test_data"
LAB = DL / "labelling_discharge"
FOLDER = DL / "test_set_v3" / "06_discharge_notes"
FIELDS = ("name", "dosage", "route", "frequency", "duration", "instructions")


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def apply() -> dict:
    keys = json.loads((LAB / "medicines.json").read_text(encoding="utf-8"))
    status = "verified" if keys.get("checked_by") else "needs_check"
    problems, cards = [], []
    for name, k in keys["docs"].items():
        tp = FOLDER / f"{name}.truth.json"
        if not tp.is_file():
            problems.append(f"{name}: no answer file in test_set_v3")
            continue
        t = json.loads(tp.read_text(encoding="utf-8"))
        text = _norm(t["raw_text"])
        for m in k["medications"]:
            for f in ("name", "dosage", "frequency", "route", "duration"):
                if m.get(f) and _norm(m[f]) not in text:
                    problems.append(f"{name}: {f} {m[f]!r} is not printed in the document")
        t["medications"] = k["medications"]
        t["medications_also_mentioned"] = k["also_mentioned"]
        t["medications_status"] = status
        t["medications_checked_by"] = keys.get("checked_by")
        if "medications" not in t["scored_fields"]:
            t["scored_fields"] = t["scored_fields"] + ["medications"]
        t["note"] = re.sub(r"\s*Medicine list not yet labelled\.", "", t.get("note", ""))
        if k.get("why"):
            t["medications_note"] = k["why"]
        tp.write_text(json.dumps(t, ensure_ascii=False, indent=1), encoding="utf-8")
        cards.append((name, t, k))
    if problems:
        sys.exit("Not applied cleanly:\n  " + "\n  ".join(problems))
    _page(cards, keys)
    return {"docs": len(cards), "status": status}


def _page(cards, keys) -> None:
    css = ("body{font:14px -apple-system,sans-serif;margin:24px;color:#1d2329;max-width:1300px}"
           ".doc{border:1px solid #d5dbe1;border-radius:8px;margin:18px 0;padding:14px}"
           ".cols{display:grid;grid-template-columns:1fr 1fr;gap:16px}"
           "pre{white-space:pre-wrap;background:#f6f8fa;padding:10px;border-radius:6px;max-height:420px;overflow:auto;"
           "font:12.5px/1.45 ui-monospace,monospace}table{border-collapse:collapse;width:100%}"
           "td,th{border-bottom:1px solid #e3e7eb;padding:4px 6px;text-align:left;vertical-align:top;font-size:13px}"
           ".why{background:#fff8e1;padding:6px 10px;border-radius:6px;margin:6px 0}.none{color:#8a6d00}"
           "mark{background:#d8f0ff}")
    out = [f"<!doctype html><meta charset='utf-8'><title>Check discharge medicines</title><style>{css}</style>",
           "<h1>Check the medicine answers: 16 discharge summaries</h1>",
           ("<p>Left: the document's text (open the file to see exactly what the AI will see). Right: the answer the "
           "AI is scored against. <b>Rule:</b> list every drug prescribed <i>for after discharge</i>, copied as "
           "printed; anything not printed is empty. Drugs only given in hospital or mentioned in passing go in "
           "<i>also mentioned</i>: not required, not penalised. Photos show page 1 only.</p>"),
           ("<p>To fix one: edit <code>downloaded_test_data/labelling_discharge/medicines.json</code>, or tell Claude "
           "the file name and the change. When all are right, tell Claude: it sets <code>checked_by</code> and "
           "rebuilds.</p>"), f"<p>Status now: <b>{'checked by ' + html.escape(keys['checked_by']) if keys.get('checked_by') else 'draft, waiting for your check'}</b></p>"]
    for i, (name, t, k) in enumerate(cards, 1):
        raw = html.escape(t["raw_text"])
        for m in k["medications"]:
            if m.get("name"):
                raw = re.sub(re.escape(html.escape(m["name"])), lambda x: f"<mark>{x.group(0)}</mark>", raw,
                             flags=re.IGNORECASE)
        rows = "".join("<tr>" + "".join(f"<td>{html.escape(m[f]) if m.get(f) else '<span class=none>—</span>'}</td>"
                                        for f in FIELDS) + "</tr>" for m in k["medications"])
        table = (f"<table><tr>{''.join(f'<th>{f}</th>' for f in FIELDS)}</tr>{rows}</table>" if rows
                 else "<p class=none><b>No medicines</b>: the AI must return an empty list.</p>")
        also = ", ".join(map(html.escape, k["also_mentioned"])) or "none"
        why = f"<div class=why>{html.escape(k['why'])}</div>" if k.get("why") else ""
        if t["route"] == "phone_photo":
            why += ("<div class=why>Photo: the AI gets only the JPG, which shows page 1. The text on the left is the "
                    "whole document, so check the answer against the photo (click the file name).</div>")
        rel = f"../test_set_v3/06_discharge_notes/{name}"
        out.append(f"<div class=doc><h3>{i}. <a href='{html.escape(rel)}'>{html.escape(name)}</a> "
                   f"<small>({html.escape(t['route'])}, {html.escape(t['source'])})</small></h3>{why}"
                   f"<div class=cols><pre>{raw}</pre><div><h4>Answer: medicines ({len(k['medications'])})</h4>"
                   f"{table}<p><b>Also mentioned</b> (not scored): {also}</p></div></div></div>")
    (LAB / "CHECK.html").write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    print(apply())
