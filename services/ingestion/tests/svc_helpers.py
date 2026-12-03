"""Service test helpers (imported by tests; fixtures live in conftest.py)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings

KEY = "test-internal-key-123"


def make_settings(fixtures_dir: Path | None = None, **kw: object) -> Settings:
    # Most service tests check the bigger JSON; the v1 (spec) profile has its own tests (test_svc_profiles.py).
    base: dict[str, object] = {"internal_api_key": KEY, "llm_provider": "anthropic", "mock_fixtures_dir": fixtures_dir,
                               "response_profile": "v1.1"}
    base.update(kw)
    return Settings(_env_file=None, **base)  # type: ignore[arg-type]


def add_fixture(fixtures_dir: Path, data: bytes, extraction: dict) -> str:
    sha = hashlib.sha256(data).hexdigest()
    (fixtures_dir / f"{sha}.json").write_text(json.dumps(extraction, ensure_ascii=False), encoding="utf-8")
    return sha


def upload(client: TestClient, data: bytes, name: str = "file.bin", key: str | None = KEY, **form: str):
    headers = {"X-Internal-API-Key": key} if key is not None else {}
    return client.post("/api/v1/ai/ingest-upload", files={"file": (name, data)}, data=form, headers=headers)


LAB_EXTRACTION = {
    "document_type": "laboratory_report",
    "language": "en",
    "organization": "Fictional Lab (synthetic)",
    "report_date_original": "2026-03-04",
    "handwriting_present": False,
    "labs": [
        {"test_name": "Hemoglobin", "value": "13.5", "unit": "g/dL", "reference_range": "13.0 - 17.0",
         "flag": None, "page": 1},
        {"test_name": "WBC", "value": "13.8", "unit": "x10^9/L", "reference_range": "4.0 - 11.0",
         "flag": "H", "page": 1},
        {"test_name": "CRP", "value": "<0.5", "unit": "mg/L", "reference_range": "< 5", "flag": None, "page": 2},
    ],
    "medications": [],
    "page_texts": [{"page": 2, "text": "CRP <0.5 mg/L"}],
}
