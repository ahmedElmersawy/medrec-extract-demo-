"""Brief service test fixtures. Tests never read `.env` and never reach the network."""

from __future__ import annotations

import pytest

pytest.importorskip("reportlab", reason="install the 'brief' extra: uv sync --extra brief")
pytest.importorskip("arabic_reshaper")
pytest.importorskip("bidi")


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for k in ("INTERNAL_API_KEY", "GEMINI_API_KEY", "BRIEF_GEMINI_API_KEY", "BRIEF_TRANSLATE_PROVIDER"):
        monkeypatch.delenv(k, raising=False)
    import socket

    def blocked(*a, **k):
        raise RuntimeError("network access attempted in a test")

    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)
