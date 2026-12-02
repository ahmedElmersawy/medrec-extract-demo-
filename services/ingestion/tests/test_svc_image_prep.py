"""Image prep: EXIF rotation applied once, HEIC irot not doubled, downscale cap, transparency, contrast."""

from __future__ import annotations

import io

import pytest
from PIL import Image

from app.services.image_prep import prepare_images
from tests.test_to_heic import _mod as to_heic
from tests.test_to_heic import marker_corner, upright_page


def jpeg_with_orientation(tag: int) -> bytes:
    stored = upright_page().rotate(to_heic().ORIENTATIONS[tag], expand=True)
    exif = Image.Exif()
    exif[274] = tag
    buf = io.BytesIO()
    stored.save(buf, format="JPEG", exif=exif.tobytes(), quality=95)
    return buf.getvalue()


def decoded(prepared) -> Image.Image:
    return Image.open(io.BytesIO(prepared.data))


@pytest.mark.parametrize("tag", [1, 3, 6, 8])
def test_jpeg_exif_orientation_applied(tag):
    [p] = prepare_images(jpeg_with_orientation(tag), kind="jpeg", max_edge=1568)
    im = decoded(p)
    assert im.size == (200, 300) and marker_corner(im) == "TL"


@pytest.mark.parametrize("tag", [1, 3, 6, 8])
def test_heic_rotated_exactly_once(tag):
    data = to_heic().make_heic(upright_page(), tag)
    [p] = prepare_images(data, kind="heif", max_edge=1568)
    im = decoded(p)
    assert im.size == (200, 300) and marker_corner(im) == "TL"


def test_downscale_cap_and_no_upscale():
    buf = io.BytesIO()
    Image.new("RGB", (4000, 3000), "white").save(buf, format="PNG")
    [big] = prepare_images(buf.getvalue(), kind="png", max_edge=1568)
    assert max(big.width, big.height) == 1568 and (big.width, big.height) == (1568, 1176)
    buf = io.BytesIO()
    Image.new("RGB", (400, 300), "white").save(buf, format="PNG")
    [small] = prepare_images(buf.getvalue(), kind="png", max_edge=1568)
    assert (small.width, small.height) == (400, 300)


def test_transparency_becomes_white_not_black():
    im = Image.new("RGBA", (100, 100), (0, 0, 0, 0))  # fully transparent black
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    [p] = prepare_images(buf.getvalue(), kind="png", max_edge=1568)
    assert decoded(p).convert("L").getpixel((50, 50)) > 240


def test_low_contrast_is_boosted():
    im = Image.new("L", (200, 200), 120)
    im.paste(140, (50, 50, 150, 150))  # faint grey-on-grey
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    [p] = prepare_images(buf.getvalue(), kind="png", max_edge=1568)
    assert p.signals.get("contrast_boosted") == 1
    g = decoded(p).convert("L")
    assert g.getpixel((100, 100)) - g.getpixel((10, 10)) > 100


def test_multipage_tiff():
    frames = [Image.new("RGB", (300, 200), c) for c in ("white", "gray", "black")]
    buf = io.BytesIO()
    frames[0].save(buf, format="TIFF", save_all=True, append_images=frames[1:])
    assert len(prepare_images(buf.getvalue(), kind="tiff", max_edge=1568)) == 3
