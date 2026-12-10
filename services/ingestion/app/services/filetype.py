"""File-type detection from magic bytes (never the extension or the client's MIME type) + limits.

Accepted: PDF, DOCX, JPEG, PNG, WEBP, TIFF (multi-page), HEIC/HEIF, AVIF, FHIR JSON (read without a model).
Rejected: empty (400); over size/pages/pixels (413); .doc and other legacy OLE2 files,
unknown types (415); encrypted PDF or DOCX, corrupt files (422).
"""

from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass
from typing import Literal

import pymupdf
from PIL import Image
from pillow_heif import register_heif_opener

from app.errors import ServiceError
from app.services.fhir_reader import looks_like_fhir

register_heif_opener()

Kind = Literal["pdf", "docx", "jpeg", "png", "webp", "tiff", "heif", "avif", "fhir", "apple_health"]
STRUCTURED_KINDS: tuple[str, ...] = ("fhir", "apple_health")  # read by code, never sent to a model
IMAGE_KINDS: frozenset[str] = frozenset({"jpeg", "png", "webp", "tiff", "heif", "avif"})
MIME: dict[str, str] = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp", "tiff": "image/tiff", "heif": "image/heif",
    "avif": "image/avif", "fhir": "application/fhir+json",
    "apple_health": "application/zip",
}

OLE2 = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
ENCRYPTED_OOXML_MARK = "EncryptedPackage".encode("utf-16-le")
HEIF_BRANDS = {b"heic", b"heix", b"hevc", b"hevx", b"heim", b"heis", b"hevm", b"hevs", b"mif1", b"msf1"}
AVIF_BRANDS = {b"avif", b"avis"}
MAX_DOCX_UNCOMPRESSED = 200 * 1024 * 1024  # zip-bomb guard


@dataclass(frozen=True)
class DetectedFile:
    kind: Kind
    mime: str
    size: int
    pages: int | None  # None for docx and FHIR (no fixed pages)

    @property
    def is_image(self) -> bool:
        return self.kind in IMAGE_KINDS


def sniff(data: bytes) -> str:
    """Return a kind, or one of: 'ole2', 'ole2_encrypted', 'zip_other', 'avif', 'unknown'.

    Formats with a fixed signature at offset 0 are checked first. A PDF header is accepted anywhere in the
    first 1 KB (allowed by the PDF spec) only when the file starts with no other known signature: an
    uncompressed ZIP holding a PDF also has "%PDF-" near its start and must stay a ZIP."""
    head = data[:64]
    if data[128:132] == b"DICM":  # DICOM scan image; its preamble may look like TIFF
        return "unknown"
    if head.startswith(b"%PDF-"):
        return "pdf"
    if head.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    if head[:4] in (b"II*\x00", b"MM\x00*"):
        return "tiff"
    if head[4:8] == b"ftyp":
        box = int.from_bytes(head[:4], "big")
        brands = {data[i:i + 4] for i in range(16, min(box, 256), 4)} | {head[8:12]}
        if head[8:12] in AVIF_BRANDS:
            return "avif"
        if brands & HEIF_BRANDS:
            return "heif"
        return "unknown"
    if head.startswith(OLE2):
        return "ole2_encrypted" if ENCRYPTED_OOXML_MARK in data else "ole2"
    if head.startswith(b"PK\x03\x04"):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                names = set(z.namelist())
        except zipfile.BadZipFile:
            return "unknown"
        if {"[Content_Types].xml", "word/document.xml"} <= names:
            return "docx"
        # Apple Health "Export All Health Data": <folder>/export.xml (+ clinical-records/*.json)
        return "apple_health" if any(n == "export.xml" or n.endswith("/export.xml") for n in names) else "zip_other"
    if b"%PDF-" in data[:1024]:
        return "pdf"
    return looks_like_fhir(data) or "unknown"


def _check_pdf(data: bytes, max_pages: int) -> int:
    # A complete PDF ends with "%%EOF" (possibly followed by a little padding). Without it the file was cut off
    # (interrupted download/upload): the PDF library would silently "repair" it and we would return a partial
    # result with rows missing and no warning. Fail closed instead.
    if b"%%EOF" not in data[-4096:]:
        raise ServiceError("corrupt_file", "The PDF is incomplete (cut off); please upload it again.")
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception as e:
        raise ServiceError("corrupt_file", "The PDF could not be opened.") from e
    with doc:
        if doc.needs_pass:
            raise ServiceError("encrypted_document", "The PDF is password-protected.")
        n = doc.page_count
    if n == 0:
        raise ServiceError("corrupt_file", "The PDF has no pages.")
    if n > max_pages:
        raise ServiceError("too_many_pages", f"The PDF has {n} pages; the limit is {max_pages}.")
    return n


def _check_docx(data: bytes) -> None:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            total = sum(i.file_size for i in z.infolist())
            z.getinfo("word/document.xml")
    except (zipfile.BadZipFile, KeyError) as e:
        raise ServiceError("corrupt_file", "The DOCX could not be opened.") from e
    if total > MAX_DOCX_UNCOMPRESSED:
        raise ServiceError("file_too_large", "The DOCX expands beyond the allowed size.")


def _check_image(data: bytes, max_pages: int, max_megapixels: float) -> int:
    try:
        with Image.open(io.BytesIO(data)) as im:
            w, h = im.size
            frames = getattr(im, "n_frames", 1)
    except Image.DecompressionBombError as e:
        raise ServiceError("image_too_large", "The image has too many pixels.") from e
    except Exception as e:
        raise ServiceError("corrupt_file", "The image could not be opened.") from e
    if w * h > max_megapixels * 1_000_000:
        raise ServiceError("image_too_large", f"The image exceeds {max_megapixels:g} megapixels.")
    if frames > max_pages:
        raise ServiceError("too_many_pages", f"The image has {frames} pages; the limit is {max_pages}.")
    return frames


def detect(data: bytes, *, max_bytes: int, max_pages: int, max_megapixels: float,
           max_export_bytes: int = 0) -> DetectedFile:
    """Detect the type and enforce limits. Raises ServiceError (fail closed) on any problem.
    `max_export_bytes`: the (larger) size limit for an Apple Health export zip."""
    if not data:
        raise ServiceError("empty_file", "The file is empty.")
    if len(data) > max(max_bytes, max_export_bytes):
        raise ServiceError("file_too_large", f"The file exceeds {max_bytes // (1024 * 1024)} MB.")
    kind = sniff(data)
    if len(data) > max_bytes and kind != "apple_health":
        raise ServiceError("file_too_large", f"The file exceeds {max_bytes // (1024 * 1024)} MB.")
    if kind == "ole2":
        raise ServiceError("legacy_doc_unsupported",
                           "Legacy Office files (.doc) are not supported; save the file as .docx or PDF.")
    if kind == "ole2_encrypted":
        raise ServiceError("encrypted_document", "The document is password-protected.")
    if kind == "fhir_xml":
        raise ServiceError("unsupported_file_type", "FHIR XML is not supported; send the FHIR data as JSON.")
    if kind in ("zip_other", "unknown"):
        raise ServiceError("unsupported_file_type",
                           "Unsupported file type. Send PDF, DOCX, JPEG, PNG, WEBP, TIFF, HEIC, AVIF, FHIR JSON "
                           "or an Apple Health export.zip.")
    if kind in STRUCTURED_KINDS:
        pages: int | None = None  # parsed (and checked) by fhir_reader / apple_health
    elif kind == "pdf":
        pages = _check_pdf(data, max_pages)
    elif kind == "docx":
        _check_docx(data)
        pages = None
    else:
        pages = _check_image(data, max_pages, max_megapixels)
    return DetectedFile(kind=kind, mime=MIME[kind], size=len(data), pages=pages)  # type: ignore[arg-type]
