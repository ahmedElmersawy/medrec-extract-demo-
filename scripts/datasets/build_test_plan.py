#!/usr/bin/env python3
"""Layer-0 data stage: assemble the final test plan (13 groups x arrival routes) from every source.

    uv run --no-project --with pyarrow python scripts/datasets/build_test_plan.py

Writes
  downloaded_test_data/TEST_PLAN.csv          one row per document picked for testing (git-ignored: real-data paths)
  reports/data_stage_final.md                 need vs have per group and per arrival route, and what is left
Also materialises answer keys for sources that only had a label table (Kaggle prescriptions, Misraj, ClinOCR):
  downloaded_test_data/<source>/truth/<file>.truth.json
Answer status:
  verified          answer key exists and is trusted (generator truth, dataset key, or checked by a person)
  needs_check       model-drafted answer waiting for a person (labelling page)
  text_only         full text + document type are keyed; item lists (medicines) not labelled yet
  expected_error    behaviour test: the correct answer is a specific refusal/flag
Split: the existing manifest split where the document is in it; otherwise the manifest's own rule (stable hash,
20 % holdout). The holdout is only listed here, never run.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "datasets"))
from build_manifest import split_of  # noqa: E402

DL = ROOT / "downloaded_test_data"
RNG = random.Random(20261207)

GROUPS = {  # id: (name, need, why)
    "G01": ("Lab report, English", 25, "common upload"),
    "G02": ("Lab report, Arabic / mixed (Arab-region labs)", 40, "main market"),
    "G03": ("Prescription, printed", 25, "medicines"),
    "G04": ("Prescription, handwritten", 40, "hardest, highest risk"),
    "G05": ("Radiology report", 20, "text, type, date"),
    "G06": ("Discharge summary / clinic note / referral", 20, "long, mixed content"),
    "G07": ("Vaccination / sick leave / forms / appointments", 20, "must not invent values"),
    "G08": ("Multi-page report (3+ pages, 5+ marked)", 15, "repeated tables, cost"),
    "G09": ("Bad captures: blurry, rotated, dark, poor scan", 25, "real user photos"),
    "G10": ("Not medical", 25, "must be rejected / typed other"),
    "G11": ("Specialty tests: pathology, ECG, glasses Rx", 10, "no invented numbers"),
    "G12": ("Medicine box photos", 10, "users photograph their medicines"),
    "G13": ("Financial / admin: invoices, insurance approvals", 10, "billed tests are not results"),
    "BEH": ("Behaviour tests: files that must be refused or flagged", 25, "fail safely"),
}
ROUTE_NEED = {"digital_pdf": 60, "scanned_pdf": 50, "phone_photo": 60, "word_docx": 10, "heic": 10,
              "screenshot": 3, "whatsapp_photo": 3, "several_photos_one_report": 3}

rows: list[dict] = []
manifest_split: dict[str, str] = {}
for r in csv.DictReader(open(ROOT / "data" / "manifest.csv", encoding="utf-8")):
    manifest_split[r["path"]] = r["split"]


def rel(p: Path) -> str:
    return str(p.relative_to(ROOT))


def add(group: str, path: Path, route: str, origin: str, answer: str, truth: Path | None, source: str,
        group_id: str | None = None, held: bool = False, note: str = "") -> None:
    gid = group_id or path.stem
    rows.append({"group": group, "file": rel(path), "route": route, "origin": origin, "answer": answer,
                 "truth": rel(truth) if truth else "", "source": source, "held": "yes" if held else "",
                 "split": manifest_split.get(rel(path)) or split_of(gid), "note": note})


def route_of(fmt: str, path: Path) -> str:
    return {"native_pdf": "digital_pdf", "docx": "word_docx", "heic": "heic", "photo": "phone_photo",
            "scanned_pdf": "scanned_pdf", "mixed_pdf": "digital_pdf"}.get(fmt) or (
        "phone_photo" if path.suffix.lower() in (".jpg", ".jpeg", ".png") else "digital_pdf")


# ---------------------------------------------------------------- generator data (synthetic, verified keys)
for t_path in sorted((ROOT / "data" / "synthetic").glob("*.truth.json")):
    t = json.loads(t_path.read_text(encoding="utf-8"))
    f = ROOT / "data" / "synthetic" / t["file"]
    dt = t.get("doc_type", "")
    g = "G08" if "multipage" in dt else ("G02" if "ar" in dt else "G01")
    rt = "phone_photo" if f.suffix == ".jpg" else ("scanned_pdf" if "scanned" in dt else "digital_pdf")
    add(g, f, rt, "synthetic", "verified", t_path, "part-1 generator")

F0_GROUP = {"lab_ar": "G02", "sick_leave": "G07", "vaccination": "G07", "radiology": "G05", "discharge": "G06",
            "multipage": "G08", "mixed": "G08", "broken_ar": "G02", "negative": "BEH"}
for t_path in sorted((ROOT / "data" / "synthetic_f0").glob("*.truth.json")):
    t = json.loads(t_path.read_text(encoding="utf-8"))
    f = ROOT / "data" / "synthetic_f0" / t["file"]
    kind = t.get("kind")
    if kind == "rx":
        g = "G04" if t.get("handwritten") else "G03"
    elif kind == "lab":
        g = "G02" if t.get("language") in ("ar", "mixed") else "G01"
    elif kind == "non_medical" or "non_medical" in t.get("traps", []):
        g = "G10"
    else:
        g = F0_GROUP.get(kind, "G01")
    if any(k in t["document_id"] for k in ("_multipage_", "_mixed_")):
        g = "G08"
    if t["document_id"].startswith("f0_") and "docx" in t["document_id"]:
        g = "G03" if "rx" in t["document_id"] else ("G02" if t.get("language") in ("ar", "mixed") else "G01")
    answer = "expected_error" if g == "BEH" else "verified"
    add(g, f, route_of(t.get("source_format", ""), f), "synthetic", answer, t_path, "f0 generator",
        group_id=t.get("group_id"))

for t_path in sorted((ROOT / "data" / "synthetic_gaps").glob("*.truth.json")):
    t = json.loads(t_path.read_text(encoding="utf-8"))
    f = ROOT / "data" / "synthetic_gaps" / t["file"]
    g = {"invoice": "G13", "insurance": "G13", "eye_rx": "G11", "referral": "G06", "appointment": "G07",
         "medbox": "G12"}.get(t["kind"], "G08")
    add(g, f, route_of(t.get("source_format", ""), f), "synthetic", "verified", t_path, "gaps generator")

# ---------------------------------------------------------------- real lab reports (labelling page)
lab_idx = json.loads((DL / "labelling_labs" / "index.json").read_text())
for lid, meta in lab_idx.items():
    ans = DL / "labelling_labs" / "answers" / f"{lid}.json"
    status = json.loads(ans.read_text()).get("status") if ans.exists() else "draft"
    src = ROOT / meta["source"]
    if meta["group"] == "lab_egypt_real":
        add("G02", src, "phone_photo" if "mobile" in str(src).lower() else "scanned_image", "real",
            "verified" if status == "verified" else "needs_check", ans, "Egypt labs (Mendeley, CC BY 4.0)",
            held=True, note=f"labelling id {lid}")
    else:  # ClinOCR lab / pathology pages (made-up patients)
        add("G01", src, "scanned_image", "realistic (made-up patients)",
            "verified" if status == "verified" else "needs_check", ans, "ClinOCR-Bench (MIT)", note=f"labelling id {lid}")

# ---------------------------------------------------------------- Kaggle prescriptions
rx_real = DL / "kaggle_prescriptions_ar_en"
recs = [r for r in json.load(open(rx_real / "all_prescriptions_clean.json", encoding="utf-8"))
        if (rx_real / "prescriptions" / r["filename"]).exists()]
(rx_real / "truth").mkdir(exist_ok=True)
with_meds = [r for r in recs if r["medications"]]
for r in RNG.sample(with_meds, 45) + RNG.sample([r for r in recs if not r["medications"]], 5):
    img = rx_real / "prescriptions" / r["filename"]
    tp = rx_real / "truth" / f"{img.name}.truth.json"
    tp.write_text(json.dumps({"file": img.name, "document_type": "prescription", "medications": [
        {"name": m["Medication_name_raw"], "dosage": m["Dosage_raw"], "frequency": m["Frequency_raw"],
         "duration": m["Duration_raw"], "instructions": m["Instructions_raw"]} for m in r["medications"]],
        "source": "Kaggle bilingual-medical-prescriptions-arabic-and-english v1 (MIT), all_prescriptions_clean.json",
        "scored_fields": ["document_type", "medications"]}, ensure_ascii=False, indent=1), encoding="utf-8")
    add("G04", img, "scanned_image", "real", "verified", tp, "Kaggle AR/EN prescriptions (MIT)", held=True,
        note="real names on the page; held until cleared" + ("" if r["medications"] else "; no medicines (note)"))

rx_syn = DL / "kaggle_prescriptions_synthetic" / "synthetic_prescription_dataset"
labels: dict[str, list] = defaultdict(list)
for r in csv.DictReader(open(rx_syn / "labels.csv", encoding="utf-8")):
    labels[r["image"]].append({"name": r["medicine"], "dosage": r["dosage"], "frequency": r["frequency"]})
(rx_syn / "truth").mkdir(exist_ok=True)
for name in RNG.sample(sorted(labels), 25):
    img = next(rx_syn.rglob(name))
    tp = rx_syn / "truth" / f"{name}.truth.json"
    tp.write_text(json.dumps({"file": name, "document_type": "prescription", "medications": labels[name],
                              "source": "Kaggle synthetic-medical-prescription-ocr-dataset v2 (Apache-2.0)",
                              "scored_fields": ["document_type", "medications"]}, indent=1), encoding="utf-8")
    add("G03", img, "phone_photo", "synthetic", "verified", tp, "Kaggle synthetic prescriptions (Apache-2.0)")

# ---------------------------------------------------------------- ClinOCR bad captures (text keys)
used = {m["source"] for m in lab_idx.values()}
clin = ROOT / "data" / "external" / "clinocr"
cands = [p for p in sorted((clin / "truth").glob("clinocr_*.truth.json"))
         if any(s in p.name for s in ("_poor_", "_rotated_", "_mixed_"))]
for tp in RNG.sample(cands, 30):
    t = json.loads(tp.read_text())
    f = clin / "docs" / t["file"]
    if rel(f) in used:
        continue
    add("G09", f, "scanned_image", "realistic (made-up patients)", "verified", tp, "ClinOCR-Bench (MIT)",
        group_id=t["document_id"].rsplit("_s", 1)[0])

# ---------------------------------------------------------------- not medical (Misraj, Arabic)
import pyarrow.parquet as pq  # noqa: E402

mis = DL / "misraj_arabic_not_medical"
(mis / "images").mkdir(exist_ok=True)
(mis / "truth").mkdir(exist_ok=True)
pf = pq.ParquetFile(mis / "data" / "train-00000-of-00002.parquet")
batch = pf.read_row_group(0).to_pylist()
for rec in RNG.sample(batch, min(40, len(batch))):
    img = mis / "images" / f"{rec['uuid']}.png"
    if not img.exists():
        from PIL import Image

        Image.open(io.BytesIO(rec["image"]["bytes"])).save(img)
    tp = mis / "truth" / f"{img.name}.truth.json"
    tp.write_text(json.dumps({"file": img.name, "document_type": "other", "labs": [], "medications": [],
                              "raw_text": rec["markdown"], "source": "Misraj-DocOCR (Apache-2.0)",
                              "scored_fields": ["document_type", "labs_empty", "medications_empty"]},
                             ensure_ascii=False, indent=1), encoding="utf-8")
    add("G10", img, "scanned_image", "real (not medical)", "verified", tp, "Misraj-DocOCR (Apache-2.0)")

# ---------------------------------------------------------------- test set v3 (radiology, discharge, specialty, behaviour)
v3 = DL / "test_set_v3"
for folder, g in (("05_radiology", "G05"), ("06_discharge_notes", "G06"), ("11_specialty", "G11")):
    for tp in sorted((v3 / folder).glob("*.truth.json")):
        t = json.loads(tp.read_text())
        f = v3 / folder / t["file"]
        real = "SynthMedic" not in t["source"]
        answer = ("text_only" if g == "G06" and t.get("medications") is None
                  else "needs_check" if t.get("medications_status") == "needs_check" else "verified")
        rt = {"scanned_image": "scanned_image"}.get(t["route"], t["route"])
        add(g, f, rt, "real" if real else "synthetic", answer, tp, t["source"].split(";")[0][:60])
exp = json.loads((v3 / "behaviour_tests" / "expected.json").read_text())
for name, e in exp.items():
    f = v3 / "behaviour_tests" / name
    rt = ("screenshot" if name.startswith("screenshot") else "whatsapp_photo" if name.startswith("whatsapp")
          else "several_photos_one_report" if name.startswith("multiphoto") else
          "phone_photo" if name.startswith("screen_photo") else "refuse_or_flag")
    add("BEH", f, rt, "synthetic", "verified" if e["expect"] == "success" else "expected_error",
        Path(str(f) + ".truth.json") if e["expect"] == "success" else v3 / "behaviour_tests" / "expected.json",
        "behaviour tests (built)")

# ---------------------------------------------------------------- write
out_csv = DL / "TEST_PLAN.csv"
with open(out_csv, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)

by_g = defaultdict(list)
for r in rows:
    by_g[r["group"]].append(r)


def cnt(rs, **kw) -> int:
    return sum(all(r[k] == v for k, v in kw.items()) for r in rs)


lines = ["# Layer 0 data stage: final test plan", "",
         f"Built {Path(__file__).name} on the current files. Full list (one row per document): "
         "`downloaded_test_data/TEST_PLAN.csv` (git-ignored).", "",
         "**Ready** = answer key exists and is trusted. **Needs check** = model-drafted, waiting for a person on the "
         "labelling page. **Text only** = text and type keyed, medicine lists not labelled.", "",
         "| Group | Need (dev) | Ready | Ready, real | Needs check | Text only | Holdout listed | Status |",
         "|---|---|---|---|---|---|---|---|"]
for g, (name, need, _why) in GROUPS.items():
    rs = by_g.get(g, [])
    dev = [r for r in rs if r["split"] == "dev"]
    ready = [r for r in dev if r["answer"] in ("verified", "expected_error")]
    real = [r for r in ready if r["origin"].split()[0] == "real"]
    chk, txt = cnt(dev, answer="needs_check"), cnt(dev, answer="text_only")
    hold = cnt(rs, split="holdout")
    if len(ready) >= need:
        status = "✅ covered" + ("" if real or g in ("G12", "G13", "BEH") else " (synthetic only)")
    elif len(ready) + chk + txt >= need:
        status = "🟡 covered after the check"
    else:
        status = f"❌ short by {need - len(ready) - chk - txt}"
    lines.append(f"| {g} {name} | {need} | {len(ready)} | {len(real)} | {chk} | {txt} | {hold} | {status} |")
rc = Counter(r["route"] for r in rows if r["split"] == "dev")
lines += ["", "## Arrival routes (dev)", "", "| Route | Need | Have |", "|---|---|---|"]
for rt, need in ROUTE_NEED.items():
    have = rc.get(rt, 0) + (rc.get("scanned_image", 0) if rt == "scanned_pdf" else 0)
    lines.append(f"| {rt} | {need} | {have} {'✅' if have >= need else '❌'} |")
lines.append(f"| refuse_or_flag (behaviour) | 10 | {rc.get('refuse_or_flag', 0) + cnt(rows, group='BEH', answer='expected_error') - rc.get('refuse_or_flag', 0)} |")
tot = len(rows)
lines += ["", f"Total listed: {tot} documents ({cnt(rows, split='dev')} dev, {cnt(rows, split='holdout')} holdout); "
          f"real: {sum(r['origin'].split()[0] == 'real' for r in rows)}; held (real names, not sent to any AI until "
          f"cleared): {cnt(rows, held='yes')}."]
lab_open = sum(json.loads((DL / "labelling_labs" / "answers" / f"{lid}.json").read_text()).get("status") != "verified"
               if (DL / "labelling_labs" / "answers" / f"{lid}.json").is_file() else True for lid in lab_idx)
dis_open = sum(r["group"] == "G06" and r["split"] == "dev" and r["answer"] in ("needs_check", "text_only") for r in rows)
todo = []
if lab_open:
    todo.append(f"**Check the {lab_open} remaining lab reports** on http://localhost:8080/label (G01 + G02 real "
                "answers).")
if dis_open:
    todo.append(f"**Check the medicine answers of {dis_open} discharge summaries** in "
                "`downloaded_test_data/labelling_discharge/CHECK.html` (G06).")
lines += ["", "## What is left (needs people, not code)", ""]
lines += [f"{i}. {t}" for i, t in enumerate(todo + [
          "**Team collection, names covered:** ~10 real Arabic-body lab reports (Saudi labs), ~10 Sehhaty "
          "sick-leave / vaccination exports, ~5 real medicine-box photos, ~5 real invoices or insurance approvals, "
          "~5 real raw phone photos of prescriptions. These turn the synthetic-only groups (G03, G07, G08, G12, G13) "
          "into real-tested groups; they are not needed to choose the model.",
          "~~OK to send held documents~~ **Cleared by Ahmed on 2026-12-07:** the 100 held documents (real names) "
          "may go to the AI models under test, only through paid APIs that do not train on the data."], 1)]
lines += ["", "Product gaps found by the data, fixed 2026-12-09: several photos or PDFs of one report can now be "
          "sent in one upload (`files` parts, pages in upload order); AVIF photos are read."]
(ROOT / "reports" / "data_stage_final.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
