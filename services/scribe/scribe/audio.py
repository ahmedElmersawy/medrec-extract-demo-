"""Audio checks by the file's bytes (never its name): format, size. Nothing is written to disk (S7, S8)."""

from __future__ import annotations

from dataclasses import dataclass

from scribe.errors import ServiceError


@dataclass(frozen=True)
class Audio:
    data: bytes
    format: str  # wav, mp3, m4a, ogg, webm, flac, aac, amr
    mime: str
    filename: str


MIME = {"wav": "audio/wav", "mp3": "audio/mpeg", "m4a": "audio/mp4", "ogg": "audio/ogg", "webm": "audio/webm",
        "flac": "audio/flac", "aac": "audio/aac", "amr": "audio/amr"}


def sniff(data: bytes) -> str | None:
    h = data[:64]
    if h[:4] == b"RIFF" and h[8:12] == b"WAVE":
        return "wav"
    if h[4:8] == b"ftyp":
        brand = h[8:12]
        if brand.startswith((b"qt", b"avif", b"heic", b"mif1")):  # video / images in the same container
            return None
        return "m4a"
    if h[:4] == b"OggS":
        return "ogg"
    if h[:4] == b"\x1a\x45\xdf\xa3":
        return "webm"
    if h[:4] == b"fLaC":
        return "flac"
    if h[:6] == b"#!AMR\n" or h[:9] == b"#!AMR-WB\n":
        return "amr"
    if h[:3] == b"ID3":
        return "mp3"
    if len(h) >= 2 and h[0] == 0xFF:
        if h[1] & 0xF6 == 0xF0:  # ADTS AAC (layer bits 00)
            return "aac"
        if h[1] & 0xE0 == 0xE0:  # MPEG audio frame sync
            return "mp3"
    return None


def check(data: bytes, filename: str, max_bytes: int) -> Audio:
    if not data:
        raise ServiceError("empty_file", "The audio file is empty.")
    if len(data) > max_bytes:
        raise ServiceError("file_too_large", f"The audio file exceeds {max_bytes // (1024 * 1024)} MB.")
    fmt = sniff(data)
    if fmt is None:
        raise ServiceError("unsupported_media_type",
                           "Not a supported audio file (M4A, MP3, WAV, OGG/Opus, WebM, FLAC, AAC, AMR).")
    return Audio(data=data, format=fmt, mime=MIME[fmt], filename=f"visit.{fmt}")
