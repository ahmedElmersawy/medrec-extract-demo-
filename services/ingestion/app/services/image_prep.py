"""Photo/scan preparation in memory: EXIF orientation, RGB, downscale to the vision cap.
HEIC/HEIF decodes through pillow-heif. Multi-page TIFF yields one image per page."""

from __future__ import annotations

import io

from PIL import Image, ImageOps, ImageSequence
from pillow_heif import register_heif_opener

register_heif_opener()


def _encode(im: Image.Image) -> tuple[bytes, str]:
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=90)
    return buf.getvalue(), "image/jpeg"


def prepare_images(data: bytes, *, max_edge: int) -> list[tuple[bytes, str]]:
    out: list[tuple[bytes, str]] = []
    with Image.open(io.BytesIO(data)) as im:
        for frame in ImageSequence.Iterator(im):
            f = ImageOps.exif_transpose(frame.copy()).convert("RGB")
            f.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)  # only ever shrinks
            out.append(_encode(f))
    return out
