#!/usr/bin/env python3
"""Download the external evaluation datasets into data/external/<id>/raw/ (git-ignored).

Idempotent: a file whose SHA-256 already matches data/external/manifest_external.csv is not
downloaded again, and partial downloads (*.part) are never treated as complete. Items whose
credentials or tools are missing are SKIPPED with a message; the run continues.

Groups (choose with --datasets, comma-separated; default "core,gap"):
  core    egypt_labs (Mendeley), arabic_rx (Kaggle, pinned version), clinocr (HF, pinned revision),
          clinocr_templates (GitHub templates/ + ground_truth/, pinned commit)
  gap     items found by the gap search (reports/dataset_gap_search.md)
  extras  misraj_dococr (only with --datasets +extras or extras)
  or any item id.

Usage:
    uv run python scripts/datasets/fetch_external.py                      # core + gap
    uv run python scripts/datasets/fetch_external.py --datasets +extras   # core + gap + extras
    uv run python scripts/datasets/fetch_external.py --datasets clinocr --dry-run

Credentials: Kaggle needs ~/.kaggle/kaggle.json (or KAGGLE_USERNAME/KAGGLE_KEY) and `kagglehub`;
gated Hugging Face sets need HF_TOKEN. Contact for the User-Agent: DATA_CONTACT_EMAIL (optional;
without it no personal detail is sent).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path
from urllib.parse import quote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "external"
MANIFEST = OUT / "manifest_external.csv"
MAX_MB_DEFAULT = 3072
CHUNK = 1 << 20

# Pins (record what was evaluated; bump deliberately).
CLINOCR_HF_REVISION = "b1b1a42f87f7ff4c4d104f812f98652a69975125"
MISRAJ_HF_REVISION = "7177bf70f77ce259890d6af0bef53f18faf26ec9"
ARABIC_RX_KAGGLE = "nooralzoghby/bilingual-medical-prescriptions-arabic-and-english/versions/1"

ITEMS: list[dict] = [
    # ---- core
    {"id": "egypt_labs", "group": "core", "kind": "mendeley", "src": "bygfmk4rx9", "version": "2", "doc_type": "lab",
         "lang": "en (AR/EN headers)", "licence": "CC BY 4.0", "eval_only": "n", "real_patient_docs": "yes"},
    {"id": "arabic_rx", "group": "core", "kind": "kaggle", "src": ARABIC_RX_KAGGLE, "doc_type": "prescription",
         "lang": "mixed", "licence": "MIT (Kaggle API licenseName, 2026-12-02)", "eval_only": "n", "real_patient_docs": "likely"},
    {"id": "clinocr", "group": "core", "kind": "hf", "src": "ClinOCR-Bench/ClinOCR-Bench", "revision": CLINOCR_HF_REVISION,
         "doc_type": "other", "lang": "en", "licence": "MIT (HF card + GitHub LICENSE)", "eval_only": "n",
         "real_patient_docs": "no"},
    {"id": "clinocr_templates", "group": "core", "kind": "github_dirs", "src": "ClinOCR-Bench/ClinOCR-Bench",
         "dirs": ["templates", "ground_truth"], "files": ["index.csv", "LICENSE", "README.md"], "doc_type": "other",
         "lang": "en", "licence": "MIT (GitHub LICENSE)", "eval_only": "n", "real_patient_docs": "no"},
    # ---- gap search (reports/dataset_gap_search.md); all eval-only
    {"id": "ksu_sickleave_docx", "group": "gap", "kind": "url",
         "src": "https://sa.ksu.edu.sa/sites/sa.ksu.edu.sa/files/maradiah.docx", "doc_type": "form", "lang": "mixed",
         "licence": "none stated - eval-only", "eval_only": "y", "real_patient_docs": "no"},
    {"id": "crelio_ar_sample", "group": "gap", "kind": "url",
         "src": "https://creliohealth.com/assets/all-brochures/smart-reports/SmartReportArabic.pdf", "doc_type": "lab",
         "lang": "ar", "licence": "proprietary (copyright notice) - eval-only", "eval_only": "y", "real_patient_docs": "no"},
    {"id": "bh_moh_vacc_cert", "group": "gap", "kind": "url",
         "src": "https://www.moh.gov.bh/Content/Upload/File/637473881841190597-vaccination-certificates-6.pdf",
         "doc_type": "vaccination", "lang": "mixed", "licence": "none stated - eval-only", "eval_only": "y",
         "real_patient_docs": "no"},
    {"id": "sa_moh_immunization_schedule", "group": "gap", "kind": "url",
         "src": "https://www.moh.gov.sa/en/HealthAwareness/EducationalContent/HealthTips/Documents/Immunization-Schedule.pdf",
         "doc_type": "other", "lang": "mixed", "licence": "none stated - eval-only (vocabulary only)", "eval_only": "y",
         "real_patient_docs": "no"},
    {"id": "sa_moh_lung_protocol_neg", "group": "gap", "kind": "url",
         "src": "https://www.moh.gov.sa/Ministry/MediaCenter/Publications/Documents/Lung-Cancer-Screening-Protocol.pdf",
         "doc_type": "other", "lang": "en", "licence": "none stated - eval-only", "eval_only": "y", "real_patient_docs": "no"},
    {"id": "sfda_local_drugs_2023", "group": "gap", "kind": "manual", "src": "https://www.sfda.gov.sa/ar/node/89193",
         "doc_type": "vocabulary", "lang": "mixed", "licence": "unclear - SFDA open data, no named licence",
         "eval_only": "y", "real_patient_docs": "no"},
    # ---- extras
    {"id": "misraj_dococr", "group": "extras", "kind": "hf", "src": "Misraj/Misraj-DocOCR", "revision": MISRAJ_HF_REVISION,
         "doc_type": "other", "lang": "ar", "licence": "Apache-2.0", "eval_only": "n", "real_patient_docs": "no"},
]
FIELDS = ["id", "path", "bytes", "sha256", "source", "pin", "doc_type", "lang", "licence", "eval_only",
          "real_patient_docs"]


class Skip(Exception):
    """Item cannot be fetched here (missing credentials/tool): reported, never fatal."""


def user_agent() -> str:
    contact = os.environ.get("DATA_CONTACT_EMAIL", "").strip()
    return "medrec-eval-fetch/0.2" + (f" (contact: {contact})" if contact else "")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()


def load_manifest() -> dict[tuple[str, str], dict]:
    if not MANIFEST.exists():
        return {}
    with MANIFEST.open(encoding="utf-8") as f:
        return {(r["id"], r["path"]): r for r in csv.DictReader(f)}


def save_manifest(rows: dict[tuple[str, str], dict]) -> None:
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    with MANIFEST.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(rows.values(), key=lambda r: (r["id"], r["path"])))


def download(url: str, dest: Path, max_bytes: int, known_sha: str | None = None) -> Path:
    """Stream `url` to `dest` (https only) with a byte cap; write *.part, rename when complete."""
    if urlsplit(url).scheme != "https":
        raise ValueError("only https downloads are allowed")
    if dest.exists() and (known_sha is None or sha256(dest) == known_sha):
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": user_agent()})
    total = 0
    with urllib.request.urlopen(req, timeout=60) as r, part.open("wb") as f:
        final_scheme = urlsplit(r.geturl()).scheme
        if final_scheme != "https":
            raise ValueError("redirected to a non-https URL")
        while chunk := r.read(CHUNK):
            total += len(chunk)
            if total > max_bytes:
                f.close()
                part.unlink(missing_ok=True)
                raise ValueError(f"download exceeds {max_bytes // CHUNK} MB cap")
            f.write(chunk)
    part.replace(dest)
    return dest


def safe_extract(zpath: Path, dest: Path, max_bytes: int) -> list[Path]:
    """Extract a zip without path traversal and with an uncompressed-size cap."""
    out = []
    with zipfile.ZipFile(zpath) as z:
        if sum(i.file_size for i in z.infolist()) > max_bytes:
            raise ValueError("zip expands beyond the size cap")
        for info in z.infolist():
            target = (dest / info.filename).resolve()
            if not str(target).startswith(str(dest.resolve()) + os.sep):
                raise ValueError(f"unsafe path in zip: {info.filename!r}")
            if info.is_dir():
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst, CHUNK)
            out.append(target)
    return out


def fetch_url(item: dict, raw: Path, max_bytes: int, manifest: dict) -> list[Path]:
    name = urlsplit(item["src"]).path.rsplit("/", 1)[-1] or f"{item['id']}.bin"
    rel = str((raw / name).relative_to(ROOT))
    known = manifest.get((item["id"], rel), {}).get("sha256")
    return [download(item["src"], raw / name, max_bytes, known)]


def fetch_mendeley(item: dict, raw: Path, max_bytes: int, manifest: dict) -> list[Path]:
    files = [p for p in raw.rglob("*") if p.is_file() and not p.name.endswith((".part", ".zip"))]
    if files:  # already extracted
        return files
    url = f"https://data.mendeley.com/public-api/zip/{item['src']}/download/{item['version']}"
    zpath = download(url, raw.parent / f"{item['id']}.zip", max_bytes)
    files = safe_extract(zpath, raw, max_bytes * 2)
    zpath.unlink()  # keep only the extracted files (the manifest hashes each one)
    return files


def fetch_hf(item: dict, raw: Path, max_bytes: int, manifest: dict) -> list[Path]:
    try:
        from huggingface_hub import snapshot_download
    except ImportError as e:
        raise Skip("huggingface_hub not installed (uv sync --extra datasets)") from e
    try:
        snapshot_download(repo_id=item["src"], repo_type="dataset", revision=item["revision"], local_dir=raw,
                          token=os.environ.get("HF_TOKEN") or None)
    except Exception as e:  # gated / auth / network
        if "401" in str(e) or "403" in str(e) or "gated" in str(e).lower():
            raise Skip("gated on Hugging Face: set HF_TOKEN after accepting the terms") from e
        raise
    return [p for p in raw.rglob("*") if p.is_file() and ".cache" not in p.parts]


def fetch_github_dirs(item: dict, raw: Path, max_bytes: int, manifest: dict) -> list[Path]:
    api = f"https://api.github.com/repos/{item['src']}"

    def get_json(url: str):
        req = urllib.request.Request(url, headers={"User-Agent": user_agent(), "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)

    sha = get_json(f"{api}/commits/main")["sha"]
    item["pin"] = sha
    out: list[Path] = []
    paths = list(item.get("files", []))
    for d in item["dirs"]:
        stack = [d]
        while stack:
            cur = stack.pop()
            for e in get_json(f"{api}/contents/{quote(cur)}?ref={sha}"):
                if e["type"] == "dir":
                    stack.append(e["path"])
                elif e["type"] == "file":
                    paths.append(e["path"])
    for p in sorted(paths):
        url = f"https://raw.githubusercontent.com/{item['src']}/{sha}/{quote(p)}"
        rel = str((raw / p).relative_to(ROOT))
        out.append(download(url, raw / p, max_bytes, manifest.get((item["id"], rel), {}).get("sha256")))
    return out


def fetch_kaggle(item: dict, raw: Path, max_bytes: int, manifest: dict) -> list[Path]:
    has_creds = (Path.home() / ".kaggle" / "kaggle.json").exists() or (
        os.environ.get("KAGGLE_USERNAME") and os.environ.get("KAGGLE_KEY"))
    if not has_creds:
        raise Skip("no Kaggle credentials (~/.kaggle/kaggle.json or KAGGLE_USERNAME/KAGGLE_KEY)")
    try:
        import kagglehub
    except ImportError as e:
        raise Skip("kagglehub not installed (uv sync --extra datasets)") from e
    cache = Path(kagglehub.dataset_download(item["src"]))  # pinned version
    if not any(raw.iterdir()):
        shutil.copytree(cache, raw, dirs_exist_ok=True)
    return [p for p in raw.rglob("*") if p.is_file()]


def fetch_manual(item: dict, raw: Path, max_bytes: int, manifest: dict) -> list[Path]:
    files = [p for p in raw.iterdir() if p.is_file()] if raw.exists() else []
    if not files:
        raise Skip(f"manual download: open {item['src']} and save the file into {raw.relative_to(ROOT)}/")
    return files


FETCHERS = {"url": fetch_url, "mendeley": fetch_mendeley, "hf": fetch_hf, "github_dirs": fetch_github_dirs,
            "kaggle": fetch_kaggle, "manual": fetch_manual}


def select(spec: str) -> list[dict]:
    parts = [s.strip() for s in spec.split(",") if s.strip()]
    if any(p.startswith("+") for p in parts):  # "+extras" = defaults plus extras
        parts = ["core", "gap"] + [p.lstrip("+") for p in parts]
    if "all" in parts:
        return list(ITEMS)
    return [it for it in ITEMS if it["group"] in parts or it["id"] in parts]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--datasets", default="core,gap")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-mb", type=int, default=MAX_MB_DEFAULT, help="per-download size cap")
    args = ap.parse_args(argv)
    items = select(args.datasets)
    if not items:
        print(f"no datasets match {args.datasets!r}")
        return 2
    manifest = load_manifest()
    status: list[tuple[str, str, str]] = []
    for item in items:
        raw = OUT / item["id"] / "raw"
        if args.dry_run:
            print(f"[dry-run] {item['id']:30s} {item['kind']:12s} {item['src']}")
            continue
        try:
            raw.mkdir(parents=True, exist_ok=True)
            files = FETCHERS[item["kind"]](item, raw, args.max_mb * CHUNK, manifest)
        except Skip as e:
            status.append((item["id"], "skipped", str(e)))
            print(f"[skip] {item['id']}: {e}")
            continue
        except Exception as e:  # keep going; summarise at the end
            status.append((item["id"], "failed", f"{type(e).__name__}: {e}"))
            print(f"[FAIL] {item['id']}: {type(e).__name__}: {e}")
            continue
        manifest = {k: v for k, v in manifest.items() if k[0] != item["id"]}
        pin = item.get("pin") or item.get("revision") or item.get("version") or ""
        for p in files:
            rel = str(p.relative_to(ROOT))
            manifest[(item["id"], rel)] = {"id": item["id"], "path": rel, "bytes": p.stat().st_size, "sha256": sha256(p),
                                               "source": item["src"], "pin": pin, "doc_type": item["doc_type"],
                                               "lang": item["lang"], "licence": item["licence"],
                                               "eval_only": item["eval_only"],
                                               "real_patient_docs": item["real_patient_docs"]}
        status.append((item["id"], "ok", f"{len(files)} files"))
        print(f"[ok] {item['id']}: {len(files)} files")
    if not args.dry_run:
        save_manifest(manifest)
        print(f"\nwrote {MANIFEST.relative_to(ROOT)} ({len(manifest)} rows)")
        for sid, st, msg in status:
            print(f"  {st:8s} {sid:30s} {msg}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
