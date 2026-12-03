"""Send your own files to the locally running ingestion service and save each JSON answer to a file.

    uv run python -m tools.try_document path/to/photo.jpg other.pdf ...

Start the service first (`make service`). Results go to data/runs/manual/<file name>.json (git-ignored).
The service itself keeps nothing; this helper saves the RESPONSE on your machine so you can read it.
Only send documents you are allowed to send to the model provider (no real patient documents unless
consented and de-identified).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx

REPO = Path(__file__).resolve().parent.parent
ENV = REPO / "services" / "ingestion" / ".env"
OUT = REPO / "data" / "runs" / "manual"
URL = "http://127.0.0.1:8000/api/v1/ai/ingest-upload"


def internal_key() -> str:
    for line in ENV.read_text(encoding="utf-8").splitlines():
        if line.startswith("INTERNAL_API_KEY="):
            return line.split("=", 1)[1].strip()
    sys.exit(f"INTERNAL_API_KEY not found in {ENV}")


def main(paths: list[str]) -> int:
    if not paths:
        print(__doc__)
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    key = internal_key()
    for p in map(Path, paths):
        try:
            r = httpx.post(URL, headers={"X-Internal-API-Key": key}, timeout=300,
                           files={"file": (p.name, p.read_bytes())}, data={"document_id": p.stem})
        except httpx.ConnectError:
            sys.exit("The service is not running: start it with `make service` (or ask Claude to start it).")
        body = r.json()
        out = OUT / f"{p.name}.json"
        out.write_text(json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8")
        if body.get("status") == "success":
            print(f"{p.name}: {body['document_type']} · {len(body['labs'])} labs · {len(body['medications'])} "
                  f"medications · review: {body['needs_review']} {body['review_reasons']}")
        else:
            print(f"{p.name}: ERROR {r.status_code} {body.get('error_code')}: {body.get('message')}")
        print(f"   saved -> {out.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
