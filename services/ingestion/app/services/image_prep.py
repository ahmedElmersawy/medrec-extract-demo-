"""Photo/scan preparation in memory: orientation, RGB, mild contrast fix, downscale to the cap.

Orientation:
  - HEIC/HEIF: libheif (pillow-heif) applies the `irot`/`imir` boxes on decode and reports EXIF
    Orientation as 1. We apply NOTHING else, so a file carrying both `irot` and EXIF 6 (as iPhones
    write) is rotated exactly once. Tested with o1/o3/o6/o8 round trips.
  - Everything else: EXIF Orientation via ImageOps.exif_transpose.
Transparency is flattened onto white (not black). Low-contrast images get autocontrast.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field

from PIL import Image, ImageOps, ImageSequence, ImageStat
from pillow_heif import register_heif_opener

register_heif_opener()

MIN_CONTRAST_STD = 30.0  # config/routing.yaml photo.min_contrast_std


@dataclass
class PreparedImage:
    data: bytes
    media_type: str
    width: int
    height: int
    signals: dict[str, float | int | str] = field(default_factory=dict)


def _to_rgb(im: Image.Image) -> Image.Image:
    if im.mode in ("RGBA", "LA", "PA") or (im.mode == "P" and "transparency" in im.info):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, "white")
        bg.paste(im, mask=im.getchannel("A"))
        return bg
    if im.mode.startswith("I"):  # 16/32-bit grey (some TIFF scans)
        im = im.point(lambda v: v * (1 / 256)).convert("L")
    return im.convert("RGB")


def prepare_frame(frame: Image.Image, *, kind: str, max_edge: int) -> PreparedImage:
    f = frame.copy()
    signals: dict[str, float | int | str] = {"orig_w": f.width, "orig_h": f.height}
    if kind != "heif":
        f = ImageOps.exif_transpose(f)
    f = _to_rgb(f)
    std = ImageStat.Stat(f.convert("L")).stddev[0]
    signals["contrast_std"] = round(std, 1)
    if std < MIN_CONTRAST_STD:
        f = ImageOps.autocontrast(f, cutoff=1)
        signals["contrast_boosted"] = 1
    f.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)  # only ever shrinks
    buf = io.BytesIO()
    f.save(buf, format="JPEG", quality=90)
    return PreparedImage(buf.getvalue(), "image/jpeg", f.width, f.height, signals)


def prepare_images(data: bytes, *, kind: str, max_edge: int) -> list[PreparedImage]:
    with Image.open(io.BytesIO(data)) as im:
        return [prepare_frame(fr, kind=kind, max_edge=max_edge) for fr in ImageSequence.Iterator(im)]
