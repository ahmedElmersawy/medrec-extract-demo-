"""Helpers shared by translator tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from translator.config import Settings
from translator.llm.base import Explainer
from translator.main import create_app

KEY = "test-internal-key"
H = {"X-Internal-API-Key": KEY, "X-Patient-Consent": "store,ai,abroad"}  # tests use made-up reports


def tr_settings(**kw) -> Settings:
    return Settings(_env_file=None, internal_api_key=KEY, **kw)


def tr_client(explainer: Explainer | None = None, **kw) -> TestClient:
    return TestClient(create_app(tr_settings(**kw), explainer=explainer))
