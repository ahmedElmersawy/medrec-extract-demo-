#!/usr/bin/env python3
"""Download the external items marked `fits: yes` in reports/dataset_gap_search.md.

Everything lands in data/external/<id>/ (git-ignored). The script writes
data/external/manifest_external.csv with sha256, size and licence so the main
manifest.csv can merge it.

Usage:
    python scripts/datasets/fetch_external.py            # all items
    python scripts/datasets/fetch_external.py --only crelio_ar_sample ksu_sickleave_docx
    python scripts/datasets/fetch_external.py --dry-run

Hugging Face items need `pip install huggingface_hub`.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "external"

# id, kind, source, gaps, doc_type, language, licence, redistribute
ITEMS = [
    dict(id="ksu_sickleave_docx", kind="url",
         src="https://sa.ksu.edu.sa/sites/sa.ksu.edu.sa/files/maradiah.docx",
         gaps="1,2,3,4", doc_type="medical_report_form", lang="ar+en",
         licence="none stated - eval-only", redistribute="no"),
    dict(id="crelio_ar_sample", kind="url",
         src="https://creliohealth.com/assets/all-brochures/smart-reports/SmartReportArabic.pdf",
         gaps="2,3,4", doc_type="lab_report", lang="ar",
         licence="proprietary (copyright notice) - eval-only", redistribute="no"),
    dict(id="bh_moh_vacc_cert", kind="url",
         src="https://www.moh.gov.bh/Content/Upload/File/637473881841190597-vaccination-certificates-6.pdf",
         gaps="3,5", doc_type="vaccination_record", lang="ar+en",
         licence="none stated - eval-only", redistribute="no"),
    dict(id="sa_moh_immunization_schedule", kind="url",
         src="https://www.moh.gov.sa/en/HealthAwareness/EducationalContent/HealthTips/Documents/Immunization-Schedule.pdf",
         gaps="2,3,5", doc_type="vaccination_schedule", lang="ar+en",
         licence="none stated - eval-only", redistribute="no"),
    dict(id="sa_moh_lung_protocol_neg", kind="url",
         src="https://www.moh.gov.sa/Ministry/MediaCenter/Publications/Documents/Lung-Cancer-Screening-Protocol.pdf",
         gaps="3", doc_type="negative_text_layer", lang="en",
         licence="none stated - eval-only", redistribute="no"),
    dict(id="sfda_local_drugs_2023", kind="manual",
         src="https://www.sfda.gov.sa/ar/node/89193",
         gaps="2", doc_type="vocabulary", lang="ar+en",
         licence="unclear - SFDA open data, no named licence", redistribute="ask"),
    dict(id="misraj_dococr", kind="hf",
         src="Misraj/Misraj-DocOCR",
         gaps="2", doc_type="arabic_ocr_control", lang="ar",
         licence="Apache-2.0", redistribute="yes"),
]

UA = "Mozilla/5.0 (Feature0 eval data fetch; contact: [your email])"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_url(item: dict, dest_dir: Path) -> list[Path]:
    name = item["src"].rsplit("/", 1)[-1] or f"{item['id']}.bin"
    dest = dest_dir / name
    if dest.exists():
        return [dest]
    req = urllib.request.Request(item["src"], headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r, dest.open("wb") as f:
        f.write(r.read())
    return [dest]


def fetch_hf(item: dict, dest_dir: Path) -> list[Path]:
    try:
        from huggingface_hub import snapshot_download
    except ImportError:
        sys.exit("pip install huggingface_hub  (needed for HF items)")
    snapshot_download(repo_id=item["src"], repo_type="dataset", local_dir=dest_dir)
    return [p for p in dest_dir.rglob("*") if p.is_file() and ".cache" not in p.parts]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    rows = []
    for item in ITEMS:
        if args.only and item["id"] not in args.only:
            continue
        dest_dir = OUT / item["id"]
        if args.dry_run:
            print(f"[dry-run] {item['id']:32s} {item['kind']:6s} {item['src']}")
            continue
        dest_dir.mkdir(parents=True, exist_ok=True)
        try:
            if item["kind"] == "url":
                files = fetch_url(item, dest_dir)
            elif item["kind"] == "hf":
                files = fetch_hf(item, dest_dir)
            else:
                print(f"[manual] {item['id']}: open {item['src']} and save the file into {dest_dir}")
                files = [p for p in dest_dir.iterdir() if p.is_file()]
        except Exception as e:  # keep going; report at the end
            print(f"[FAIL] {item['id']}: {e}")
            continue
        for p in files:
            rows.append(dict(id=item["id"], path=str(p.relative_to(ROOT)), bytes=p.stat().st_size,
                             sha256=sha256(p), source=item["src"], gaps=item["gaps"],
                             doc_type=item["doc_type"], lang=item["lang"],
                             licence=item["licence"], redistribute=item["redistribute"]))
            print(f"[ok] {item['id']}: {p.name}")

    if rows:
        man = OUT / "manifest_external.csv"
        with man.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        print(f"wrote {man} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
