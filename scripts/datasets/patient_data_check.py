#!/usr/bin/env python3
"""Local-only patient-data check (counts only). Runs OCR ON THIS MACHINE (RapidOCR / ONNX, no network)
on a seeded sample of images and counts how many show a patient name, an ID/MRN or a phone number.

It NEVER prints, logs or saves the recognised text. Output:
  reports/patient_data_check.md                         counts per dataset (committed)
  data/external/<id>/patient_check/contact_sheet.jpg    the sampled images, for YOU to confirm by eye
                                                        (git-ignored; not opened by any assistant/provider)

Detection rules (per OCR row; a label counts only if a value follows it on the same row):
  name   "patient name", "name", "pt name", "mr./mrs./ms.", "الاسم", "اسم المريض"
  id     "patient id", "mrn", "file no", "national id", "ref no", "lab no", "id no", "رقم الملف",
         "الرقم القومي", or a 14-digit Egyptian national-ID shape
  phone  Egyptian mobile (01[0125]########, +20...), or a generic 10+ digit phone shape after "tel/phone/mob"

Usage:
    uv run python scripts/datasets/patient_data_check.py --datasets egypt_labs,arabic_rx --n 20
"""
from __future__ import annotations

import argparse
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXTS = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}

NAME = re.compile(r"(patient'?s?\s*name|\bname\b|\bpt\.?\s*name|\bmr\.|\bmrs\.|\bms\.|الاسم|اسم\s*المريض)"
                  r"\s*[:\-]?\s*(?P<v>\S.{1,})", re.IGNORECASE)
IDL = re.compile(r"(patient\s*id|\bmrn\b|file\s*no|national\s*id|ref\.?\s*no|lab\s*no|\bid\s*no|\bcode\b|"
                 r"رقم\s*الملف|الرقم\s*القومي)\s*[:\-#.]?\s*(?P<v>[A-Za-z0-9٠-٩][\w٠-٩\-/]{2,})",
                 re.IGNORECASE)
NATIONAL_ID = re.compile(r"(?<!\d)[23]\d{13}(?!\d)")
PHONE = re.compile(r"(?<!\d)(?:\+?20|0)1[0125]\d{8}(?!\d)|(?:tel|phone|mob(?:ile)?)\s*[:.]?\s*\+?\d[\d\s\-]{8,}\d",
                   re.IGNORECASE)
ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def ocr_rows(engine, path: Path) -> list[str]:
    result, _ = engine(str(path))
    boxes = []
    for box, text, _score in result or []:
        ys = [pt[1] for pt in box]
        xs = [pt[0] for pt in box]
        boxes.append(((min(ys) + max(ys)) / 2, max(ys) - min(ys), min(xs), text))
    boxes.sort()
    rows: list[list[tuple[float, str]]] = []
    last_y, last_h = None, None
    for y, h, x, text in boxes:
        if last_y is not None and abs(y - last_y) <= 0.6 * max(h, last_h or h):
            rows[-1].append((x, text))
        else:
            rows.append([(x, text)])
        last_y, last_h = y, h
    return [" ".join(t for _, t in sorted(r)).translate(ARABIC_DIGITS) for r in rows]


def classify(rows: list[str]) -> dict[str, bool]:
    joined = "\n".join(rows)
    return {
        "name": any(NAME.search(r) for r in rows),
        "id": any(IDL.search(r) for r in rows) or bool(NATIONAL_ID.search(joined)),
        "phone": bool(PHONE.search(joined)),
    }


def contact_sheet(paths: list[Path], out: Path) -> None:
    from PIL import Image

    thumbs = []
    for p in paths:
        with Image.open(p) as im:
            im = im.convert("RGB")
            im.thumbnail((360, 510))
            thumbs.append(im.copy())
    cols = 5
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 370, rows * 520), "white")
    for i, t in enumerate(thumbs):
        sheet.paste(t, ((i % cols) * 370 + 5, (i // cols) * 520 + 5))
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=80)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--datasets", default="egypt_labs,arabic_rx")
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--seed", type=int, default=20261202)
    args = ap.parse_args(argv)
    try:
        from rapidocr_onnxruntime import RapidOCR
    except ImportError:
        sys.exit("needs rapidocr-onnxruntime (uv sync --extra datasets)")
    engine = RapidOCR()
    lines = ["# Patient-data check (local OCR, counts only)", "",
             ("OCR ran **locally** (RapidOCR/ONNX, no network) on a seeded sample. No recognised text was printed, "
             "saved or sent anywhere. A label counts only if a value follows it on the same line. These are "
             "automatic counts: confirm them with the local contact sheet "
             "(`data/external/<id>/patient_check/contact_sheet.jpg`, git-ignored) before deciding."), "",
             f"Seed `{args.seed}`, up to {args.n} images per dataset.", "",
             "| dataset | sampled | name visible | ID/MRN visible | phone visible | any identifier |",
             "|---|---|---|---|---|---|"]
    for ds in [d.strip() for d in args.datasets.split(",") if d.strip()]:
        raw = ROOT / "data" / "external" / ds / "raw"
        files = sorted(p for p in raw.rglob("*") if p.is_file() and p.suffix.lower() in EXTS) if raw.exists() else []
        if not files:
            lines.append(f"| {ds} | 0 | — | — | — | not downloaded |")
            print(f"{ds}: not downloaded, skipped")
            continue
        sample = random.Random(args.seed).sample(files, min(args.n, len(files)))
        counts = {"name": 0, "id": 0, "phone": 0, "any": 0}
        for p in sample:
            c = classify(ocr_rows(engine, p))
            for k, v in c.items():
                counts[k] += v
            counts["any"] += any(c.values())
        contact_sheet(sample, ROOT / "data" / "external" / ds / "patient_check" / "contact_sheet.jpg")
        lines.append(f"| {ds} | {len(sample)} | {counts['name']} | {counts['id']} | {counts['phone']} | {counts['any']} |")
        print(f"{ds}: sampled={len(sample)} name={counts['name']} id={counts['id']} phone={counts['phone']} "
              f"any={counts['any']}")
    lines += ["", "Until you clear a dataset, it is excluded from real (API) runs by default (D54)."]
    (ROOT / "reports" / "patient_data_check.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
