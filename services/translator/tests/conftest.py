"""Translator test fixtures. Tests never read `.env`, never see real keys and never reach the network."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from tr_helpers import tr_client

SECRET_ENV = ("ANTHROPIC_API_KEY", "OPENROUTER_API_KEY", "GEMINI_API_KEY", "INTERNAL_API_KEY", "LLM_PROVIDER",
              "LLM_MODEL")


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for k in SECRET_ENV:
        monkeypatch.delenv(k, raising=False)
    import socket

    def blocked(*a, **k):
        raise RuntimeError("network access attempted in a test")

    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)


@pytest.fixture
def client() -> TestClient:
    return tr_client()
