"""Write each AI service's API contract (OpenAPI 3) to docs/api/<service>.json, for the backend team.

    uv run python tools/export_openapi.py          # write
    uv run python tools/export_openapi.py --check  # fail when a file is out of date (tests/test_api_contracts.py)

In production the services do not serve /openapi.json (D141): these files are the contract.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "api"
for p in ("services/ingestion", "services/translator", "services/record", "services/scribe", "services/brief",
          "services/assistant", "services/connect", "."):
    sys.path.insert(0, str(ROOT / p))

SERVICES = {  # name: (module of create_app, module of Settings)
    "ingestion": ("app.main", "app.config"),
    "translator": ("translator.main", "translator.config"),
    "record": ("record.main", "record.config"),
    "scribe": ("scribe.main", "scribe.config"),
    "brief": ("brief.main", "brief.config"),
    "assistant": ("assistant.main", "assistant.config"),
    "connect": ("connect.main", "connect.config"),
}


def contracts() -> dict[str, str]:
    import importlib
    import logging

    os.environ.pop("APP_ENV", None)
    logging.disable(logging.WARNING)  # the default settings warn about missing keys: expected here
    out = {}
    for name, (main, config) in SERVICES.items():
        app = importlib.import_module(main).create_app(importlib.import_module(config).Settings(_env_file=None))
        out[name] = json.dumps(app.openapi(), indent=1, sort_keys=True, ensure_ascii=False) + "\n"
    logging.disable(logging.NOTSET)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    stale = []
    for name, text in contracts().items():
        f = OUT / f"{name}.json"
        if a.check:
            if not f.is_file() or f.read_text() != text:
                stale.append(f.name)
        else:
            OUT.mkdir(parents=True, exist_ok=True)
            f.write_text(text)
            print(f"{f.relative_to(ROOT)}: {len(json.loads(text)['paths'])} paths")
    if stale:
        print("out of date (run tools/export_openapi.py):", ", ".join(stale))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
