"""Connect service fixtures. Tests never read `.env` and never reach the network: a fake EHR answers through
respx, and every host "resolves" to a public test address."""

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for k in ("INTERNAL_API_KEY", "APP_ENV", "CONNECT_REDIRECT_URIS", "CONNECT_DIRECTORY_PATH",
              "CONNECT_PRIVATE_KEY_PEM", "CONNECT_EPIC_CLIENT_ID"):
        monkeypatch.delenv(k, raising=False)
    import socket

    def blocked(*a, **k):
        raise RuntimeError("network access attempted in a test")

    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)
