#!/usr/bin/env python3
"""Convert every dataset to the shared truth format and build data/manifest.csv + the coverage matrix.

One row per document: doc_id, dataset, path, doc_type, source_format, language, hijri, handwritten, pages,
labeled (n/draft/verified), split (dev/holdout), licence, eval_only, plus group_id / notes.

Split: holdout if sha256(f"{seed}:{group_id}") falls in the lowest 20 % -> stable when data is added, and every
file of one source document (HEIC copies, a ClinOCR template's docx + scans) lands in the same split.

    uv run python scripts/datasets/build_manifest.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEED = 20261202
HOLDOUT = 0.20
EXT = ROOT / "data" / "external"
FIELDS = ["doc_id", "dataset", "path", "doc_type", "source_format", "language", "hijri", "handwritten", "pages",
          "labeled", "split", "licence", "eval_only", "group_id", "truth", "real_patient_docs", "notes"]
KIND_TO_TYPE = {"lab": "lab", "rx": "prescription", "sick_leave": "form", "vaccination": "vaccination",
                "radiology": "radiology", "discharge": "discharge", "non_medical": "other", "negative": "other"}


def split_of(group_id: str) -> str:
    h = int(hashlib.sha256(f"{SEED}:{group_id}".encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    return "holdout" if h < HOLDOUT else "dev"


def rel(p: Path) -> str:
    return str(p.relative_to(ROOT))


def yn(b: bool) -> str:
    return "y" if b else "n"


# ------------------------------------------------------------------------------------------ synthetic

def part1_rows() -> list[dict]:
    rows = []
    for tp in sorted((ROOT / "data" / "synthetic").glob("*.truth.json")):
        t = json.loads(tp.read_text(encoding="utf-8"))
        doc_type = "lab"
        if t["doc_type"] == "text_heavy":
            import pymupdf

            with pymupdf.open(tp.parent / t["file"]) as d:
                doc_type = "radiology" if "RADIOLOGY" in d[0].get_text().upper() else "discharge"
        fmt = {"digital": "native_pdf", "scanned": "scanned_pdf", "photo": "photo"}[t["medium"]]
        rows.append({"doc_id": t["document_id"], "dataset": "synthetic", "path": rel(tp.parent / t["file"]),
                         "doc_type": doc_type, "source_format": fmt, "language": "mixed" if t["lang"] == "ar_en" else "en",
                         "hijri": yn("hijri_date" in t["traps"]), "handwritten": "n", "pages": t["page_count"],
                         "labeled": "verified", "licence": "own (synthetic)", "eval_only": "n", "group_id": t["document_id"],
                         "truth": rel(tp), "real_patient_docs": "no", "notes": "part-1 generator"})
    return rows


def f0_rows() -> list[dict]:
    rows = []
    for tp in sorted((ROOT / "data" / "synthetic_f0").glob("*.truth.json")):
        t = json.loads(tp.read_text(encoding="utf-8"))
        fmt = t["source_format"]
        rows.append({"doc_id": t["document_id"], "dataset": "synthetic_f0", "path": rel(tp.parent / t["file"]),
                         "doc_type": KIND_TO_TYPE.get(t["kind"], "other"),
                         "source_format": {"mixed_pdf": "native_pdf", "doc": "other", "negative": "native_pdf"}.get(fmt, fmt),
                         "language": t.get("language") or "en", "hijri": yn(t.get("hijri", False)),
                         "handwritten": yn(t.get("handwritten", False)), "pages": t.get("page_count", 0),
                         "labeled": "verified", "licence": "own (synthetic)", "eval_only": "n", "group_id": t["group_id"],
                         "truth": rel(tp), "real_patient_docs": "no",
                         "notes": ";".join(x for x in [fmt if fmt == "mixed_pdf" else "",
                                                    "negative" if t["kind"] == "negative" else "",
                                                    f"derived_from={t['derived_from']}" if t.get("derived_from") else ""]
                                        if x)})
    return rows


# ------------------------------------------------------------------------------------------ external

def _template_type(text: str) -> str:
    """Heuristic document type of a ClinOCR template (draft, not verified)."""
    t = text.lower()
    for kw, ty in (("discharge", "discharge"), ("radiolog", "radiology"), ("imaging", "radiology"),
                   ("mri ", "radiology"), ("ct ", "radiology"), ("x-ray", "radiology"), ("prescription", "prescription"),
                   ("laboratory", "lab"), ("lab result", "lab"), ("immuniz", "vaccination"), ("vaccin", "vaccination")):
        if kw in t:
            return ty
    return "other"


def clinocr_rows() -> list[dict]:
    raw = EXT / "clinocr" / "raw"
    if not raw.exists():
        return []
    import pyarrow.parquet as pq

    sys.path.insert(0, str(ROOT / "services" / "ingestion"))
    from app.services.docx_reader import read_docx

    tmpl_dir = EXT / "clinocr_templates" / "raw" / "templates"
    ttype = {}
    for d in sorted(tmpl_dir.glob("*.docx")) if tmpl_dir.exists() else []:
        n = int(re.search(r"(\d+)", d.stem).group(1))
        ttype[n] = _template_type(read_docx(d.read_bytes()).text[:3000])
    docs_dir, truth_dir = EXT / "clinocr" / "docs", EXT / "clinocr" / "truth"
    docs_dir.mkdir(parents=True, exist_ok=True)
    truth_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for pf in sorted(raw.rglob("*.parquet")):
        for r in pq.read_table(pf).to_pylist():
            did = f"clinocr_{r['doc_id']}"
            img = docs_dir / f"{did}.jpg"
            if not img.exists():
                img.write_bytes(r["image"]["bytes"])
            truth = {"document_id": did, "dataset": "clinocr", "file": img.name, "status": "verified",
                     "scored_fields": ["raw_text"], "raw_text": r["ground_truth"], "subset": r["subset"],
                     "template": r["template"], "hf_split": pf.stem.split("-")[0],
                     "document_type_draft": ttype.get(r["template"], "other"), "results": [], "medications": []}
            tp = truth_dir / f"{did}.truth.json"
            tp.write_text(json.dumps(truth, ensure_ascii=False, indent=1), encoding="utf-8")
            rows.append({"doc_id": did, "dataset": "clinocr", "path": rel(img), "doc_type": ttype.get(r["template"], "other"),
                             "source_format": "image", "language": "en", "hijri": "n",
                             "handwritten": yn(r["subset"] in ("handwriting", "mixed")), "pages": 1, "labeled": "verified",
                             "licence": "MIT (HF card + GitHub LICENSE)", "eval_only": "n",
                             "group_id": f"clinocr_t{r['template']}", "truth": rel(tp), "real_patient_docs": "no",
                             "notes": f"subset={r['subset']};truth=raw_text only;doc_type=heuristic"})
    for d in sorted(tmpl_dir.glob("*.docx")) if tmpl_dir.exists() else []:
        n = int(re.search(r"(\d+)", d.stem).group(1))
        rows.append({"doc_id": f"clinocr_template_{n}", "dataset": "clinocr_templates", "path": rel(d),
                         "doc_type": ttype[n], "source_format": "docx", "language": "en", "hijri": "n", "handwritten": "n", "pages": 1,
                         "labeled": "n", "licence": "MIT (GitHub LICENSE)", "eval_only": "n", "group_id": f"clinocr_t{n}",
                         "truth": "", "real_patient_docs": "no",
                         "notes": "no field truth; PDF export pending (no LibreOffice; Word automation not run)"})
    return rows


def egypt_rows() -> list[dict]:
    raw = EXT / "egypt_labs" / "raw"
    truth_dir = EXT / "egypt_labs" / "truth"
    stubs = {}
    for tp in truth_dir.glob("*.truth.json") if truth_dir.exists() else []:
        t = json.loads(tp.read_text(encoding="utf-8"))
        stubs[t["source"]] = (t.get("status", "todo"), rel(tp))
    rows = []
    for p in sorted(raw.rglob("*.jpg")) if raw.exists() else []:
        r = rel(p)
        status, tpath = stubs.get(r, ("n", ""))
        did = "egypt_" + hashlib.sha1(r.encode()).hexdigest()[:10]
        rows.append({"doc_id": did, "dataset": "egypt_labs", "path": r, "doc_type": "lab", "source_format": "image",
                         "language": "mixed", "hijri": "n", "handwritten": "n", "pages": 1,
                         "labeled": {"todo": "n", "draft": "draft", "verified": "verified"}.get(status, "n"),
                         "licence": "CC BY 4.0", "eval_only": "n", "group_id": did, "truth": tpath, "real_patient_docs": "yes",
                         "notes": "HOLD: patient-data check pending your clearance; scan type unknown"})
    return rows


GAP = [
    ("crelio_ar_sample", "lab", "native_pdf", "ar", "n", "proprietary - eval-only",
     "broken text layer (reversed word order) on every page; must route to vision; truth: pages 6-8 draft"),
    ("bh_moh_vacc_cert", "vaccination", "native_pdf", "mixed", "n", "none stated - eval-only",
     "placeholder values (XXXX): expect no invented values"),
    ("sa_moh_lung_protocol_neg", "other", "native_pdf", "en", "n", "none stated - eval-only",
     "negative: junk OCR layer must route to vision; document_type other"),
]


def gap_rows() -> list[dict]:
    rows = []
    for gid, dt, fmt, lang, hj, lic, note in GAP:
        for p in sorted((EXT / gid / "raw").glob("*.pdf")):
            import pymupdf

            with pymupdf.open(p) as doc:
                pages = doc.page_count
            tp = EXT / gid / "truth" / f"{gid}.truth.json"
            status = json.loads(tp.read_text(encoding="utf-8"))["status"] if tp.exists() else "n"
            rows.append({"doc_id": gid, "dataset": gid, "path": rel(p), "doc_type": dt, "source_format": fmt, "language": lang,
                             "hijri": hj, "handwritten": "n", "pages": pages, "labeled": {"todo": "n"}.get(status, status),
                             "licence": lic, "eval_only": "y", "group_id": gid, "truth": rel(tp) if tp.exists() else "",
                             "real_patient_docs": "no", "notes": note})
    return rows


# ------------------------------------------------------------------------------------------ outputs

def coverage(rows: list[dict]) -> tuple[list[str], list[tuple]]:
    docs: Counter = Counter()
    labeled: Counter = Counter()
    text_only: Counter = Counter()
    for r in rows:
        if "negative" in r["notes"]:
            continue
        key = (r["source_format"], r["language"], r["doc_type"], r["handwritten"])
        docs[key] += 1
        if r["labeled"] == "verified" and "raw_text only" in r["notes"]:
            text_only[key] += 1
        else:
            labeled[key] += r["labeled"] == "verified"
    lines = [("| source_format | language | doc_type | handwritten | docs | labeled: fields (verified) | "
             "labeled: raw text only | flag |"), "|---|---|---|---|---|---|---|---|"]
    thin = []
    for key in sorted(docs):
        flag = "**< 5**" if labeled[key] < 5 else ""
        if labeled[key] < 5:
            thin.append(key)
        lines.append(f"| {' | '.join(key)} | {docs[key]} | {labeled[key]} | {text_only[key]} | {flag} |")
    return lines, thin


def main() -> int:
    rows = part1_rows() + f0_rows() + egypt_rows() + clinocr_rows() + gap_rows()
    for r in rows:
        r["split"] = split_of(r["group_id"])
    out = ROOT / "data" / "manifest.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    by_ds: dict[str, Counter] = defaultdict(Counter)
    for r in rows:
        by_ds[r["dataset"]][r["doc_type"]] += 1
    cov, thin = coverage(rows)
    split = Counter((r["dataset"], r["split"]) for r in rows)
    lab = Counter((r["dataset"], r["labeled"]) for r in rows)
    lines = ["# Dataset counts and coverage matrix", "",
             f"Generated by `scripts/datasets/build_manifest.py` from `data/manifest.csv` ({len(rows)} documents).", "",
             "## Documents per dataset and type", "", "| dataset | docs | dev | holdout | verified | draft | by doc_type |",
             "|---|---|---|---|---|---|---|"]
    for ds in sorted(by_ds):
        n = sum(by_ds[ds].values())
        lines.append(f"| {ds} | {n} | {split[(ds, 'dev')]} | {split[(ds, 'holdout')]} | {lab[(ds, 'verified')]} | "
                     f"{lab[(ds, 'draft')]} | {', '.join(f'{k} {v}' for k, v in by_ds[ds].most_common())} |")
    lines += ["", "## Coverage matrix (source_format × language × doc_type × handwritten)", "",
              ("Labeled = `verified` truth only. **Fields** = labs / medications / document type / date are scored; "
              "**raw text only** = ClinOCR-Bench, whose truth is a transcription (scores `raw_text`, routing and "
              "latency, not fields). Cells with fewer than 5 field-labeled documents are flagged. Negative test "
              "files are excluded."), ""] + cov
    lines += ["", f"**{len(thin)} of {len(cov) - 2} populated cells have fewer than 5 labeled documents.**", "",
              "## Gaps that no dataset here can fill", "",
              ("- **Real Saudi documents** of any type: only your own collection (`data/private/`) or the data "
              "requests in `reports/data_request_emails.md` can fill these."),
              "- **Real Arabic-body radiology reports and discharge summaries**: none public; synthetic only.",
              "- **Real Arabic-body lab reports with field truth**: CrelioHealth sample (eval-only, truth todo) only.",
              "- **Real prescriptions**: `arabic_rx` not downloaded (needs Kaggle credentials) and on patient-data hold.",
              "- **Real HEIC photos**: none public; all HEIC files are synthetic copies.",
              ("- `egypt_labs` (260 real reports) has **no field truth** until the 40-report labelling queue is "
              "verified, and is on patient-data hold.")]
    (ROOT / "reports" / "dataset_coverage.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:14 + len(by_ds)]))
    print(f"\nwrote {rel(out)} ({len(rows)} rows) and reports/dataset_coverage.md; thin cells: {len(thin)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
