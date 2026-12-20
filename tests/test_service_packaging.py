"""Launch packaging (D141): the API contracts in docs/api match the code, every image installs pinned versions,
every service has a settings template, and the compose file runs all seven."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SERVICES = ["ingestion", "translator", "record", "scribe", "brief", "assistant", "connect"]


def test_api_contracts_are_up_to_date():
    sys.path.insert(0, str(ROOT / "tools"))
    from export_openapi import contracts

    for name, text in contracts().items():
        f = ROOT / "docs" / "api" / f"{name}.json"
        assert f.is_file() and f.read_text() == text, f"{f.name} is out of date: run tools/export_openapi.py"
        assert json.loads(text)["paths"]


def _names(text: str) -> set[str]:
    out = set()
    for line in text.splitlines():
        line = line.split("#")[0].strip()
        if line and not line.startswith("-"):
            out.add(re.split(r"[<>=!~\[; ]", line, maxsplit=1)[0].lower().replace("_", "-"))
    return out


@pytest.mark.parametrize("s", SERVICES)
def test_images_install_pinned_versions(s):
    d = ROOT / "services" / s
    pinned = (d / "requirements.txt").read_text()
    assert all("==" in x for x in pinned.splitlines() if x.strip() and not x.startswith("#"))
    assert _names((d / "requirements.in").read_text()) <= _names(pinned)
    docker = (d / "Dockerfile").read_text()
    assert f"pip install -r services/{s}/requirements.txt" in docker and "USER " in docker
    assert "HEALTHCHECK" in docker


@pytest.mark.parametrize("s", SERVICES)
def test_settings_template_has_launch_mode(s):
    env = (ROOT / "services" / s / ".env.example").read_text()
    assert "APP_ENV=" in env and "INTERNAL_API_KEY=" in env
    assert not re.search(r"(?m)^[A-Z_]*(KEY|TOKEN|SECRET)=\S", env.replace("PAID_KEY=false", ""))  # no values


def test_compose_runs_all_seven_locked_down():
    c = yaml.safe_load((ROOT / "deploy" / "docker-compose.yml").read_text())
    assert set(c["services"]) == set(SERVICES)
    for name, svc in c["services"].items():
        assert svc["read_only"] is True and svc["cap_drop"] == ["ALL"], name
        assert all(p.startswith("127.0.0.1:") for p in svc["ports"]), name  # never on a public interface


def test_dockerignore_lets_every_image_copy_its_files():
    allowed = [x[1:].rstrip("/") for x in (ROOT / ".dockerignore").read_text().splitlines() if x.startswith("!")]
    for s in SERVICES:
        for line in (ROOT / "services" / s / "Dockerfile").read_text().splitlines():
            if line.startswith("COPY "):
                for src in line.split()[1:-1]:
                    assert any(src.rstrip("/").startswith(a) for a in allowed), (s, src)
