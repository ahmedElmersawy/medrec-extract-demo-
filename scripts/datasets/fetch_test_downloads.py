#!/usr/bin/env python3
"""Download the free test sources found in reports/dataset_search_answer_keys.md into downloaded_test_data/.

    .venv/bin/python scripts/datasets/fetch_test_downloads.py [--only name ...]

Every source lands in its own subfolder. Archives are unpacked with a path check (no absolute paths, no "..").
The folder is git-ignored. Kaggle needs ~/.kaggle/access_token. Nothing here sends documents anywhere.
"""
from __future__ import annotations

import argparse
import json
import tarfile
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "downloaded_test_data"
UA = {"User-Agent": "dataset-fetch/1.0"}


def get(url: str, dest: Path, headers: dict | None = None) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size:
        return dest
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=600) as r, open(dest, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    print(f"  got {dest.relative_to(ROOT)} ({dest.stat().st_size / 1e6:.1f} MB)")
    return dest


def unpack(archive: Path, to: Path) -> None:
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as z:
            names = z.namelist()
            assert not [n for n in names if n.startswith("/") or ".." in Path(n).parts], "unsafe zip"
            z.extractall(to)
    else:
        with tarfile.open(archive) as t:
            t.extractall(to, filter="data")
    archive.unlink()


def kaggle(slug: str, version: int, name: str) -> None:
    token = (Path.home() / ".kaggle" / "access_token").read_text().strip()
    z = get(f"https://www.kaggle.com/api/v1/datasets/download/{slug}?datasetVersionNumber={version}",
            OUT / name / "download.zip", {"Authorization": f"Bearer {token}"})
    unpack(z, OUT / name)


def tcga_pathology(n_pdfs: int = 20) -> None:
    """TCGA-Reports text (Mendeley, CC BY 4.0) + a sample of the original PDFs it was made from (GDC, open)."""
    d = OUT / "tcga_pathology_reports"
    files = json.load(urllib.request.urlopen(urllib.request.Request(
        "https://data.mendeley.com/public-api/datasets/hyg5xkznpx/files?folder_id=root&version=1", headers=UA)))
    url = next(f["content_details"]["download_url"] for f in files if f["filename"] == "TCGA_Reports.csv.zip")
    if not list(d.glob("TCGA_Reports*.csv")):
        unpack(get(url, d / "TCGA_Reports.csv.zip"), d)
    flt = {"op": "and", "content": [
        {"op": "=", "content": {"field": "data_type", "value": "Pathology Report"}},
        {"op": "=", "content": {"field": "access", "value": "open"}}]}
    q = urllib.parse.urlencode({"filters": json.dumps(flt), "size": n_pdfs, "fields": "file_id,file_name"})
    hits = json.load(urllib.request.urlopen(f"https://api.gdc.cancer.gov/files?{q}", timeout=60))["data"]["hits"]
    for h in hits:
        get(f"https://api.gdc.cancer.gov/data/{h['file_id']}", d / "pdf" / h["file_name"])


def zenodo(record: int, name: str, keep: set[str] | None = None) -> None:
    rec = json.load(urllib.request.urlopen(f"https://zenodo.org/api/records/{record}", timeout=60))
    for f in rec["files"]:
        if keep and f["key"] not in keep:
            continue
        p = get(f["links"]["self"], OUT / name / f["key"])
        if p.suffix == ".zip":
            unpack(p, OUT / name)


def openi_reports() -> None:
    d = OUT / "openi_chest_xray_reports"
    if not (d / "ecgen-radiology").exists():
        unpack(get("https://openi.nlm.nih.gov/imgs/collections/NLMCXR_reports.tgz", d / "reports.tgz"), d)


def misraj() -> None:
    api = json.load(urllib.request.urlopen("https://huggingface.co/api/datasets/Misraj/Misraj-DocOCR", timeout=60))
    for s in api["siblings"]:
        if s["rfilename"].endswith(".parquet"):
            get(f"https://huggingface.co/datasets/Misraj/Misraj-DocOCR/resolve/main/{s['rfilename']}",
                OUT / "misraj_arabic_not_medical" / s["rfilename"])


SOURCES = {
    "kaggle_prescriptions_ar_en": lambda: kaggle(
        "nooralzoghby/bilingual-medical-prescriptions-arabic-and-english", 1, "kaggle_prescriptions_ar_en"),
    "kaggle_prescriptions_synthetic": lambda: kaggle(
        "priyanshuyav13/synthetic-medical-prescription-ocr-dataset", 2, "kaggle_prescriptions_synthetic"),
    "mtsamples": lambda: kaggle("tboyle10/medicaltranscriptions", 1, "mtsamples_transcribed_reports"),
    "tcga_pathology": tcga_pathology,
    "prostate_pathology_579": lambda: zenodo(14175293, "prostate_pathology_579",
                                             {"PRAD_reports_eng.xlsx", "PRAD_ground_truth.xlsx", "README.pdf"}),
    "synthmedic_discharge": lambda: zenodo(17127130, "synthmedic_discharge_summaries"),
    "openi_reports": openi_reports,
    "misraj": misraj,
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    names = ap.parse_args().only or list(SOURCES)
    failed = []
    for n in names:
        print(f"== {n}")
        try:
            SOURCES[n]()
        except Exception as e:  # keep going; report at the end
            print(f"  FAILED: {type(e).__name__}: {e}")
            failed.append(n)
    print("failed:", failed or "none")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
