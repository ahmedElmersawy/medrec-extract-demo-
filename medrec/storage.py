"""Storage layout. Originals, extracted data and runs live in separate folders.

data/originals/<sha256>/<filename>   original bytes, unchanged, read-only (+ meta.json)
data/runs/<run_id>/extracted/<approach>/<document_id>.json   extracted data (no interpretation)
data/runs/<run_id>/...               metrics, reports
data/cache/llm/                      on-disk request cache (see llm.py)
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
from dataclasses import dataclass
from pathlib import Path

from medrec import REPO_ROOT
from medrec.schema import DocumentExtraction


def data_dir() -> Path:
    return Path(os.environ.get("MEDREC_DATA_DIR", REPO_ROOT / "data"))


def originals_dir() -> Path:
    return data_dir() / "originals"


def runs_dir() -> Path:
    return data_dir() / "runs"


def cache_dir() -> Path:
    return data_dir() / "cache"


def private_dir() -> Path:
    return data_dir() / "private"


def is_private(path: Path) -> bool:
    try:
        path.resolve().relative_to(private_dir().resolve())
        return True
    except ValueError:
        return False


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass(frozen=True)
class StoredOriginal:
    document_id: str
    sha256: str
    path: Path


class OriginalIntegrityError(RuntimeError):
    pass


def store_original(src: Path, document_id: str | None = None) -> StoredOriginal:
    """Copy the original byte-for-byte into the originals store (idempotent, read-only)."""
    digest = sha256_file(src)
    dest_dir = originals_dir() / digest
    dest = dest_dir / src.name
    if dest.exists():
        if sha256_file(dest) != digest:
            raise OriginalIntegrityError(f"stored original {digest[:12]} no longer matches its hash")
    else:
        dest_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        dest.chmod(stat.S_IRUSR | stat.S_IRGRP)
        meta = {"sha256": digest, "filename": src.name, "size_bytes": dest.stat().st_size}
        (dest_dir / "meta.json").write_text(json.dumps(meta, indent=2))
    return StoredOriginal(document_id or src.stem, digest, dest)


def extracted_path(run_id: str, approach: str, document_id: str) -> Path:
    return runs_dir() / run_id / "extracted" / approach / f"{document_id}.json"


def write_extraction(run_id: str, extraction: DocumentExtraction) -> Path:
    p = extracted_path(run_id, extraction.approach or "unknown", extraction.document_id)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(extraction.model_dump_json(indent=2), encoding="utf-8")
    return p


def read_extraction(path: Path) -> DocumentExtraction:
    return DocumentExtraction.model_validate_json(path.read_text(encoding="utf-8"))
