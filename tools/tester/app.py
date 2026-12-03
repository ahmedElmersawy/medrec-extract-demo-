"""Local tester: a web page to try your own files on the ingestion service and keep every JSON answer.

    make try        # starts the service (port 8000) and this page (port 8080)
    open http://localhost:8080

The page sends each file to this small app, which forwards it to the ingestion service with the internal key
(the key never reaches the browser) and saves the JSON answer to my_test_results/. The service itself still
keeps nothing on disk. Local use only: it listens on 127.0.0.1.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

import httpx
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse

REPO = Path(__file__).resolve().parents[2]
ENV = REPO / "services" / "ingestion" / ".env"
RESULTS = REPO / "my_test_results"
SERVICE = "http://127.0.0.1:8000"

app = FastAPI(title="Ingestion tester", docs_url=None, redoc_url=None)


def internal_key() -> str:
    for line in ENV.read_text(encoding="utf-8").splitlines():
        if line.startswith("INTERNAL_API_KEY="):
            return line.split("=", 1)[1].strip()
    raise HTTPException(500, "INTERNAL_API_KEY missing in services/ingestion/.env")


@app.get("/")
def page() -> FileResponse:
    return FileResponse(Path(__file__).with_name("index.html"))


@app.get("/api/status")
def status() -> dict:
    try:
        h = httpx.get(f"{SERVICE}/health", timeout=5).json()
    except httpx.HTTPError:
        return {"service": "down"}
    return {"service": "up", "provider": h["provider"], "fallback": h["provider_fallback_to_mock"],
            "text_model": h["text_model"], "vision_model": h["vision_model"], "results_folder": "my_test_results/"}


@app.post("/api/test")
def test(file: UploadFile = File(...)) -> JSONResponse:
    data = file.file.read()
    name = Path(file.filename or "upload").name
    try:
        r = httpx.post(f"{SERVICE}/api/v1/ai/ingest-upload", headers={"X-Internal-API-Key": internal_key()},
                       files={"file": (name, data)}, data={"document_id": Path(name).stem}, timeout=600)
    except httpx.HTTPError as e:
        raise HTTPException(502, f"The ingestion service is not reachable ({type(e).__name__}). Is it running?")
    body = r.json()
    RESULTS.mkdir(exist_ok=True)
    stem = re.sub(r"[^\w.\-]+", "_", name)[:80]
    out = RESULTS / f"{datetime.now().strftime('%Y%m%d-%H%M%S')}_{stem}.json"
    out.write_text(json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8")
    return JSONResponse({"saved_as": f"my_test_results/{out.name}", "http_status": r.status_code, "result": body})


@app.get("/api/results")
def results() -> list[dict]:
    files = sorted(RESULTS.glob("*.json"), reverse=True) if RESULTS.exists() else []
    return [{"name": f.name, "bytes": f.stat().st_size} for f in files[:200]]


@app.get("/api/results/{name}")
def result(name: str) -> JSONResponse:
    f = RESULTS / Path(name).name
    if f.suffix != ".json" or not f.is_file():
        raise HTTPException(404, "not found")
    return JSONResponse({"saved_as": f"my_test_results/{f.name}", "http_status": None,
                         "result": json.loads(f.read_text(encoding="utf-8"))})
