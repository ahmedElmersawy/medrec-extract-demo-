"""Scribe test fixtures. Tests never read `.env` and never reach the network."""

from __future__ import annotations

import os

import pytest


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for k in list(os.environ):
        if k.startswith("SCRIBE_") or k in ("INTERNAL_API_KEY", "OPENAI_API_KEY", "ELEVENLABS_API_KEY",
                                            "ANTHROPIC_API_KEY", "GEMINI_API_KEY"):
            monkeypatch.delenv(k, raising=False)
    import socket

    def blocked(*a, **k):
        raise RuntimeError("network access attempted in a test")

    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)
