"""scripts/datasets/to_heic.py: iPhone-style HEIC (irot + EXIF Orientation) decodes upright once."""

from __future__ import annotations

import importlib.util
import io

import pytest
from PIL import Image, ImageDraw, ImageOps
from pillow_heif import open_heif, register_heif_opener

from medrec import REPO_ROOT

register_heif_opener()


def _mod():
    spec = importlib.util.spec_from_file_location("to_heic", REPO_ROOT / "scripts" / "datasets" / "to_heic.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def upright_page() -> Image.Image:
    """Portrait 'page' with a black marker in the TOP-LEFT corner."""
    im = Image.new("RGB", (200, 300), "white")
    ImageDraw.Draw(im).rectangle([0, 0, 50, 30], fill="black")
    return im


def marker_corner(im: Image.Image) -> str:
    g = im.convert("L")
    w, h = g.size
    boxes = {"TL": (0, 0, w // 4, h // 4), "TR": (3 * w // 4, 0, w, h // 4),
             "BL": (0, 3 * h // 4, w // 4, h), "BR": (3 * w // 4, 3 * h // 4, w, h)}
    return min(boxes, key=lambda k: sum(g.crop(boxes[k]).get_flattened_data()))


@pytest.mark.parametrize("tag", [1, 3, 6, 8])
def test_heic_roundtrip_is_upright(tag):
    data = _mod().make_heic(upright_page(), tag)
    if tag != 1:
        assert b"irot" in data  # rotation box written
        exif = Image.Exif()
        exif.load(open_heif(io.BytesIO(data)).info["exif"])
        assert exif[274] == tag  # ... AND the EXIF tag kept, like an iPhone file
    im = Image.open(io.BytesIO(data))
    assert (im.size, marker_corner(im)) == ((200, 300), "TL")
    # exif_transpose after decode must be a no-op (pillow-heif reports orientation 1) -> no double rotation
    again = ImageOps.exif_transpose(im)
    assert (again.size, marker_corner(again)) == ((200, 300), "TL")


def test_stored_pixels_are_really_rotated():
    """Guard against a vacuous test: a decoder that ignored irot would see a sideways page."""
    m = _mod()
    stored = upright_page().rotate(m.ORIENTATIONS[6], expand=True)
    assert stored.size == (300, 200) and marker_corner(stored) != "TL"
