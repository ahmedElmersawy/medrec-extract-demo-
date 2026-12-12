"""Record service test fixtures. Tests never read `.env` and never reach the network."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from rec_helpers import rec_client


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("INTERNAL_API_KEY", raising=False)
    import socket

    def blocked(*a, **k):
        raise RuntimeError("network access attempted in a test")

    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)


@pytest.fixture
def client() -> TestClient:
    return rec_client()
