"""Magic-byte detection + limits: the type comes from the bytes, never the file name."""

from __future__ import annotations

import pytest
import svc_docs as d

from app.errors import ServiceError
from app.services.filetype import detect, sniff

LIMITS = {"max_bytes": 20 * 1024 * 1024, "max_pages": 30, "max_megapixels": 80.0}


@pytest.mark.parametrize("kind,data", [
    ("pdf", d.pdf(["hello world"])),
    ("jpeg", d.image("jpeg")),
    ("png", d.image("png")),
    ("webp", d.image("webp")),
    ("heif", d.image("heif")),
    ("tiff", d.tiff(3)),
    ("docx", d.docx()),
])
def test_accepted_types(kind, data):
    f = detect(data, **LIMITS)
    assert f.kind == kind
    assert f.size == len(data)


def test_page_counts():
    assert detect(d.pdf(["a" * 60, None, "b"]), **LIMITS).pages == 3
    assert detect(d.tiff(3), **LIMITS).pages == 3
    assert detect(d.docx(), **LIMITS).pages is None


def test_extension_is_ignored():
    # a PNG named .pdf is a PNG; a PDF with junk before the header is still a PDF
    assert sniff(d.image("png")) == "png"
    assert sniff(b"junk\n" + d.pdf(["x"])) == "pdf"


@pytest.mark.parametrize("data,code,status", [
    (b"", "empty_file", 400),
    (d.legacy_doc(), "legacy_doc_unsupported", 415),
    (d.encrypted_docx(), "encrypted_document", 422),
    (d.encrypted_pdf(), "encrypted_document", 422),
    (d.xlsx_like_zip(), "unsupported_file_type", 415),
    (b"plain text, not a document", "unsupported_file_type", 415),
    (b"%PDF-1.7\n garbage", "corrupt_file", 422),
    (b"\x89PNG\r\n\x1a\n" + b"\x00" * 20, "corrupt_file", 422),
    (d.pdf(["p"] * 31), "too_many_pages", 413),
])
def test_rejections(data, code, status):
    with pytest.raises(ServiceError) as e:
        detect(data, **LIMITS)
    assert (e.value.error_code, e.value.http_status) == (code, status)


def test_size_and_pixel_limits():
    with pytest.raises(ServiceError) as e:
        detect(d.image("png"), max_bytes=10, max_pages=30, max_megapixels=80)
    assert e.value.error_code == "file_too_large"
    with pytest.raises(ServiceError) as e:
        detect(d.image("png", size=(2000, 1000)), max_bytes=10**8, max_pages=30, max_megapixels=1.0)
    assert e.value.error_code == "image_too_large"


def test_avif_is_not_heif():
    head = (24).to_bytes(4, "big") + b"ftypavif" + b"\x00\x00\x00\x00" + b"mif1avif"
    assert sniff(head + b"\x00" * 64) == "avif"


def _stored_zip_with_pdf() -> bytes:
    import io
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as z:
        z.writestr("report.pdf", d.pdf(["hemoglobin 13.5"]))
    return buf.getvalue()


def test_zip_holding_a_pdf_is_not_a_pdf():
    # an uncompressed ZIP has "%PDF-" in its first 1 KB; it must still be refused as a ZIP
    data = _stored_zip_with_pdf()
    assert b"%PDF-" in data[:1024]
    assert sniff(data) == "zip_other"
    with pytest.raises(ServiceError) as e:
        detect(data, **LIMITS)
    assert (e.value.error_code, e.value.http_status) == ("unsupported_file_type", 415)


def test_dicom_is_unsupported_not_corrupt():
    # DICOM: 128-byte preamble (here TIFF-like, as some scanners write) then "DICM"
    data = b"II*\x00" + b"\x00" * 124 + b"DICM" + b"\x00" * 256
    with pytest.raises(ServiceError) as e:
        detect(data, **LIMITS)
    assert (e.value.error_code, e.value.http_status) == ("unsupported_file_type", 415)


def test_cut_off_pdf_is_corrupt():
    full = d.pdf(["line one", "line two"])
    assert detect(full, **LIMITS).kind == "pdf"
    with pytest.raises(ServiceError) as e:
        detect(full[: len(full) * 2 // 3], **LIMITS)
    assert (e.value.error_code, e.value.http_status) == ("corrupt_file", 422)
    # padding after %%EOF (some writers add it) is still a complete PDF
    assert detect(full + b"\n" * 100, **LIMITS).kind == "pdf"


def _avif(size=(400, 300), orientation: int | None = None) -> bytes:
    import io

    from PIL import Image

    im = Image.new("RGB", size, "white")
    im.paste((200, 0, 0), (0, 0, size[0] // 4, size[1]))  # a red band on the left edge
    kw = {}
    if orientation:
        ex = Image.Exif()
        ex[0x0112] = orientation
        kw["exif"] = ex.tobytes()
    buf = io.BytesIO()
    im.save(buf, format="AVIF", **kw)
    return buf.getvalue()


def test_avif_photo_is_accepted():
    det = detect(_avif(), max_bytes=10_000_000, max_pages=30, max_megapixels=80)
    assert det.kind == "avif" and det.is_image and det.pages == 1 and det.mime == "image/avif"


def test_damaged_avif_is_corrupt_not_unsupported():
    head = (24).to_bytes(4, "big") + b"ftypavif" + b"\x00\x00\x00\x00" + b"mif1avif"
    with pytest.raises(ServiceError) as e:
        detect(head + b"\x00" * 512, max_bytes=10_000_000, max_pages=30, max_megapixels=80)
    assert e.value.error_code == "corrupt_file"


def test_rotated_avif_is_sent_upright():
    from app.services.image_prep import prepare_images

    (img,) = prepare_images(_avif(orientation=6), kind="avif", max_edge=2000)
    assert (img.width, img.height) == (300, 400)  # EXIF "rotate 90" applied: portrait
