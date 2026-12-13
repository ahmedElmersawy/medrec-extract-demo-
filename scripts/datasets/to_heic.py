#!/usr/bin/env python3
"""Make an iPhone-style HEIC test set from existing photos/scans (Gap 4).

- Picks a seeded random sample of images from --src (jpg/png/tif).
- Writes HEIC with pillow-heif the way an iPhone does. The coded pixels are
  sideways or upside down. The file carries an HEIF `irot` rotation box and also
  an EXIF Orientation tag (1, 3, 6 or 8, cycled). Checked with pillow-heif 1.9.0:
  the file contains `irot` and EXIF 274 = 6 for the o6 case.
  Correct decoders apply `irot` once and show the page upright. Two bugs this
  catches: (a) applying the EXIF tag after `irot`, which rotates twice;
  (b) decoders or converters that drop `irot` and ignore EXIF, which leave the
  page sideways.
- Writes heic_manifest.csv mapping each HEIC to its source and orientation, so
  the original answer key can be reused.

Usage:
    pip install pillow pillow-heif
    python scripts/datasets/to_heic.py --src data/egypt_labs --dst data/synthetic/heic --n 40 --seed 7
"""
from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path

from PIL import Image
from pillow_heif import register_heif_opener

register_heif_opener()

EXTS = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}  # .heic sources are skipped (no HEIC -> HEIC re-encode)
# EXIF 274 = Orientation. Tag value -> rotation a viewer must apply to display it upright.
# The pixels are pre-rotated by the inverse, so the page only looks right when EXIF is honoured.
ORIENTATIONS = {1: 0, 3: 180, 6: 90, 8: 270}  # tag -> PIL rotate() degrees (CCW); verified with ImageOps.exif_transpose


def make_heic(im: Image.Image, tag: int, quality: int = 80) -> bytes:
    """Encode an upright image as an iPhone-style HEIC: pixels stored rotated, plus EXIF Orientation
    `tag`. pillow-heif turns the tag into an `irot` box and keeps EXIF 274 = tag (verified in
    tests/test_to_heic.py), so the file carries both, like a real iPhone photo."""
    import io

    stored = im.convert("RGB").rotate(ORIENTATIONS[tag], expand=True)
    exif = Image.Exif()
    exif[274] = tag
    exif[271] = "Apple"  # Make
    exif[272] = "iPhone (synthetic)"  # Model
    buf = io.BytesIO()
    stored.save(buf, format="HEIF", quality=quality, exif=exif.tobytes())
    return buf.getvalue()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--dst", type=Path, required=True)
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--quality", type=int, default=80)
    args = ap.parse_args()

    files = sorted(p for p in args.src.rglob("*") if p.suffix.lower() in EXTS)
    if not files:
        raise SystemExit(f"no images under {args.src}")
    rng = random.Random(args.seed)
    sample = rng.sample(files, min(args.n, len(files)))
    args.dst.mkdir(parents=True, exist_ok=True)

    rows = []
    tags = list(ORIENTATIONS)
    for i, src in enumerate(sample):
        tag = tags[i % len(tags)]
        with Image.open(src) as im:
            out = args.dst / f"{src.stem}_o{tag}.heic"
            out.write_bytes(make_heic(im, tag, args.quality))
        rows.append({"heic": str(out), "source": str(src), "exif_orientation": tag,
                         "pixels_rotated_deg": ORIENTATIONS[tag]})
        print(f"{out.name}  (orientation={tag})")

    with (args.dst / "heic_manifest.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
