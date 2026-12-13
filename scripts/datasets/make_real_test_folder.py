#!/usr/bin/env python3
"""Build real_data_for_test/: a few REAL documents from every dataset link, one folder per dataset, each file
next to its known data (transcription / truth) where the dataset has one.

    uv run python scripts/datasets/make_real_test_folder.py

Sources: the downloads in data/external/ (run `make datasets` first) + 4 Misraj Arabic pages fetched through the
Hugging Face rows API. The folder is git-ignored (only its README is committed): it holds real reports, some
with visible patient details, and eval-only material that must not be redistributed.
"""
from __future__ import annotations

import json
import random
import shutil
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXT = ROOT / "data" / "external"
OUT = ROOT / "real_data_for_test"
SEED = 20261203
UA = {"User-Agent": "medrec-eval-fetch/0.2"}


def copy(src: Path, dst_dir: Path, name: str | None = None) -> Path:
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = dst_dir / (name or src.name)
    shutil.copy2(src, dst)
    return dst


def egypt(rng: random.Random) -> list[str]:
    files = sorted((EXT / "egypt_labs" / "raw").rglob("*.jpg"))
    if not files:
        return []
    d = OUT / "egypt_labs__real_lab_reports"
    for i, f in enumerate(rng.sample(files, 5), start=1):
        copy(f, d, f"egypt_lab_{i}_{f.parent.name.lower()}.jpg")
    return [f"egypt_labs: 5 real lab report images (no truth yet) -> {d.name}/"]


def clinocr(rng: random.Random) -> list[str]:
    import pyarrow.parquet as pq

    raw = EXT / "clinocr" / "raw"
    if not raw.exists():
        return []
    d = OUT / "clinocr__clinical_scans"
    n = 0
    for subset in ("normal", "handwriting", "poor", "rotated", "tables", "mixed"):
        rows = pq.read_table(raw / subset / "test-00000-of-00001.parquet",
                             columns=["doc_id", "image", "ground_truth"]).to_pylist()
        for r in rng.sample(rows, 2):
            d.mkdir(parents=True, exist_ok=True)
            (d / f"{r['doc_id']}.jpg").write_bytes(r["image"]["bytes"])
            (d / f"{r['doc_id']}.txt").write_text(r["ground_truth"], encoding="utf-8")
            n += 1
    return [(f"clinocr: {n} scans (2 each: normal, handwriting, poor quality, rotated, tables, mixed) + correct text "
            f"(.txt) -> {d.name}/")]


def clinocr_templates(rng: random.Random) -> list[str]:
    files = sorted((EXT / "clinocr_templates" / "raw" / "templates").glob("*.docx"))
    if not files:
        return []
    d = OUT / "clinocr_templates__word_documents"
    for f in rng.sample(files, 3):
        copy(f, d, f.name.replace(" ", "_"))
    return [f"clinocr_templates: 3 Word (.docx) documents -> {d.name}/"]


def single(ds: str, folder: str, what: str) -> list[str]:
    files = sorted((EXT / ds / "raw").glob("*.pdf"))
    if not files:
        return []
    d = OUT / folder
    for f in files:
        copy(f, d)
    truth = EXT / ds / "truth" / f"{ds}.truth.json"
    if truth.exists():
        copy(truth, d, "expected_results_pages_6-8_DRAFT.json")
    return [f"{ds}: {what} -> {d.name}/"]


def misraj() -> list[str]:
    url = ("https://datasets-server.huggingface.co/rows?dataset=Misraj%2FMisraj-DocOCR&config=default"
           "&split=train&offset=0&length=4")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            rows = json.load(r)["rows"]
        d = OUT / "misraj__arabic_documents"
        d.mkdir(parents=True, exist_ok=True)
        for i, row in enumerate(rows, start=1):
            src = row["row"]["image"]["src"]
            with urllib.request.urlopen(urllib.request.Request(src, headers=UA), timeout=60) as r:
                img = r.read()
            ext = ".png" if img[:4] == b"\x89PNG" else ".jpg"
            (d / f"misraj_arabic_{i}{ext}").write_bytes(img)
            (d / f"misraj_arabic_{i}.md").write_text(row["row"]["markdown"], encoding="utf-8")
        return [f"misraj_dococr: 4 Arabic document pages + correct text (.md) -> {d.name}/"]
    except Exception as e:  # network or API change: report, keep going
        return [f"misraj_dococr: FAILED to fetch ({type(e).__name__})"]


def heic(rng: random.Random) -> list[str]:
    """Real iPhone HEIC medical documents are not public: convert 2 real ClinOCR scans (MIT) to iPhone-style HEIC."""
    import importlib.util

    src_dir = OUT / "clinocr__clinical_scans"
    jpgs = sorted(src_dir.glob("*.jpg"))
    if not jpgs:
        return []
    spec = importlib.util.spec_from_file_location("to_heic", ROOT / "scripts" / "datasets" / "to_heic.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    from PIL import Image

    d = OUT / "heic__iphone_format_converted"
    d.mkdir(parents=True, exist_ok=True)
    for j, tag in zip(rng.sample(jpgs, 2), (6, 3)):
        with Image.open(j) as im:
            (d / f"{j.stem}_iphone_o{tag}.heic").write_bytes(mod.make_heic(im, tag))
        shutil.copy2(j.with_suffix(".txt"), d / f"{j.stem}_iphone_o{tag}.txt")
    return [f"HEIC: 2 real ClinOCR scans converted to iPhone HEIC (rotation tags 6 and 3) + correct text -> {d.name}/"]


def main() -> int:
    if not EXT.exists():
        sys.exit("No downloads yet: run `make datasets` first.")
    rng = random.Random(SEED)
    if OUT.exists():
        for p in OUT.iterdir():
            if p.is_dir():
                shutil.rmtree(p)
    OUT.mkdir(exist_ok=True)
    lines = (egypt(rng) + clinocr(rng) + clinocr_templates(rng)
             + single("crelio_ar_sample", "crelio__arabic_lab_report_broken_text",
                      "Arabic lab report PDF, 24 pages, broken text layer (+ draft expected results)")
             + single("bh_moh_vacc_cert", "bahrain_moh__vaccination_certificate", "bilingual vaccination certificate PDF")
             + single("sa_moh_immunization_schedule", "saudi_moh__immunization_schedule",
                      "bilingual immunization schedule PDF")
             + single("sa_moh_lung_protocol_neg", "saudi_moh__lung_protocol_scan",
                      "scanned protocol PDF with a junk OCR layer (negative test)")
             + misraj() + heic(rng))
    for line in lines:
        print(" ", line)
    total = sum(1 for p in OUT.rglob("*") if p.is_file() and p.name != "README.md")
    print(f"{total} files in {OUT.relative_to(ROOT)}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
