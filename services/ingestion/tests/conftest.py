"""Service test fixtures. Tests never read `.env` and never see real API keys."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from svc_helpers import make_settings

from app.main import create_app

SECRET_ENV = ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "INTERNAL_API_KEY", "LLM_PROVIDER", "TEXT_MODEL", "VISION_MODEL")


@pytest.fixture(autouse=True)
def _no_real_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    for k in SECRET_ENV:
        monkeypatch.delenv(k, raising=False)


@pytest.fixture
def fixtures_dir(tmp_path: Path) -> Path:
    d = tmp_path / "mock"
    d.mkdir()
    return d


@pytest.fixture
def client(fixtures_dir: Path) -> TestClient:
    return TestClient(create_app(make_settings(fixtures_dir)))
