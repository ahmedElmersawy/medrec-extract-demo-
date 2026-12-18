"""Production start-up checks of the seven services (D141): with APP_ENV=production a service with a stand-in
provider, a missing key or a short internal key refuses to start, and the API pages are off."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from medrec import launch

KEY = "k" * 40


def _pem() -> str:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa

    k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                           serialization.NoEncryption()).decode()


def _directory() -> str:
    import json
    import tempfile

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump({"version": 1, "providers": []}, f)
    return f.name


def _services():
    from app.config import Settings as IngestSettings
    from app.main import create_app as ingest_app
    from assistant.config import Settings as AssistSettings
    from assistant.main import create_app as assist_app
    from brief.config import Settings as BriefSettings
    from brief.main import create_app as brief_app
    from connect.config import Settings as ConnectSettings
    from connect.main import create_app as connect_app
    from record.config import Settings as RecordSettings
    from record.main import create_app as record_app
    from scribe.config import Settings as ScribeSettings
    from scribe.main import create_app as scribe_app
    from translator.config import Settings as TrSettings
    from translator.main import create_app as tr_app

    s = {"_env_file": None}
    return {
        # name: (create_app, settings that must be refused, settings ready for production)
        "ingestion": (ingest_app, IngestSettings(**s, llm_provider="mock", internal_api_key=KEY),
                      IngestSettings(**s, llm_provider="anthropic", anthropic_api_key="x", internal_api_key=KEY)),
        "record": (record_app, RecordSettings(**s), RecordSettings(**s, internal_api_key=KEY)),
        "scribe": (scribe_app, ScribeSettings(**s, internal_api_key=KEY),
                   ScribeSettings(**s, internal_api_key=KEY, stt_provider="openai", openai_api_key="x",
                                  llm_provider="anthropic", anthropic_api_key="x")),
        "brief": (brief_app, BriefSettings(**s, internal_api_key=KEY, questions_provider="gemini",
                                           gemini_api_key="x"),
                  BriefSettings(**s, internal_api_key=KEY)),
        "assistant": (assist_app, AssistSettings(**s, internal_api_key=KEY),
                      AssistSettings(**s, internal_api_key=KEY, llm_provider="anthropic", anthropic_api_key="x",
                                     embed_provider="gemini", gemini_api_key="x")),
        "connect": (connect_app, ConnectSettings(**s, internal_api_key=KEY, connect_redirect_uris="http://x.example/cb"),
                    ConnectSettings(**s, internal_api_key=KEY, connect_redirect_uris="https://app.example/cb",
                                    connect_directory_path=_directory(), connect_private_key_pem=_pem(),
                                    connect_epic_client_id="epic-1")),
        "translator": (tr_app, TrSettings(**s, internal_api_key="short"),
                       TrSettings(**s, internal_api_key=KEY, llm_provider="anthropic", anthropic_api_key="x")),
    }


SERVICES = ["ingestion", "record", "scribe", "brief", "assistant", "translator", "connect"]


@pytest.mark.parametrize("name", SERVICES)
def test_production_refuses_unready_settings(name, monkeypatch):
    make, bad, _ = _services()[name]
    monkeypatch.setenv("APP_ENV", "production")
    with pytest.raises(launch.LaunchError) as e:
        make(bad)
    assert "x" * 5 not in str(e.value) and KEY not in str(e.value)  # names settings, never values


@pytest.mark.parametrize("name", SERVICES)
def test_production_starts_when_ready_and_hides_api_pages(name, monkeypatch):
    make, _, good = _services()[name]
    monkeypatch.setenv("APP_ENV", "production")
    c = TestClient(make(good))
    assert c.get("/health").status_code == 200
    assert c.get("/docs").status_code == 404 and c.get("/openapi.json").status_code == 404


@pytest.mark.parametrize("name", SERVICES)
def test_development_only_warns(name, monkeypatch):
    make, bad, _ = _services()[name]
    monkeypatch.delenv("APP_ENV", raising=False)
    assert TestClient(make(bad)).get("/docs").status_code == 200


def test_key_rules_and_unknown_env(monkeypatch):
    assert launch.key_problems(None) == ["INTERNAL_API_KEY is not set"]
    assert launch.key_problems("short") and launch.key_problems(KEY) == []
    monkeypatch.setenv("APP_ENV", "prod")
    with pytest.raises(launch.LaunchError):
        launch.app_env()
