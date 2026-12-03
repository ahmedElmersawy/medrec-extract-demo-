"""Local tester: a web page to try your own files on the ingestion service and keep every JSON answer.

    make try        # starts the service (port 8000) and this page (port 8080)
    open http://localhost:8080

The page sends each file to this small app, which forwards it to the ingestion service with the internal key
(the key never reaches the browser) and saves the JSON answer to json_results/<same name as your file>.json,
with a copy of the file itself next to it (json_results/<name>.<ext>). The service itself still
keeps nothing on disk. Local use only: it listens on 127.0.0.1.
"""

from __future__ import annotations

import json
import re
import time
from datetime import datetime
from pathlib import Path

import httpx
from fastapi import Body, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from rapidfuzz.distance import Levenshtein

REPO = Path(__file__).resolve().parents[2]
ENV = REPO / "services" / "ingestion" / ".env"
RESULTS = REPO / "json_results"
SERVICE = "http://127.0.0.1:8000"
REAL = REPO / "real_data_for_test"
LOG = RESULTS / "_test_log.jsonl"  # one line per test: numbers only, never document text
DOC_EXT = {".pdf", ".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".heic", ".heif", ".docx"}
HELD_FOLDERS = {"egypt_labs__real_lab_reports"}  # real patients: sent only when you tick the box

# real_data_for_test folder -> difficulty label (ClinOCR files are labelled by their name prefix)
FOLDER_KIND = {
    "egypt_labs__real_lab_reports": "Real lab photo (Egypt)",
    "clinocr_templates__word_documents": "Word document",
    "crelio__arabic_lab_report_broken_text": "PDF, broken Arabic text",
    "bahrain_moh__vaccination_certificate": "Digital PDF, Arabic+English",
    "saudi_moh__immunization_schedule": "Digital PDF, Arabic+English",
    "saudi_moh__lung_protocol_scan": "Scanned PDF",
    "misraj__arabic_documents": "Arabic page (image)",
    "heic__iphone_format_converted": "iPhone HEIC photo",
}
CLINOCR_KIND = {"normal": "Clear scan", "handwriting": "Handwriting", "poor": "Poor quality scan",
                "rotated": "Rotated scan", "tables": "Tables", "mixed": "Mixed (print + handwriting)"}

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
            "text_model": h["text_model"], "vision_model": h["vision_model"], "results_folder": "json_results/"}


def real_file(name: str) -> Path | None:
    """The real_data_for_test file with this name, if the uploaded file came from there."""
    if not REAL.exists():
        return None
    return next((p for p in REAL.rglob("*") if p.name == name and p.suffix.lower() in DOC_EXT and p.is_file()), None)


def kind_of(name: str, src: Path | None) -> str:
    if src is None:
        return "Your own upload"
    folder = src.parent.name
    if folder == "clinocr__clinical_scans":
        return CLINOCR_KIND.get(name.split("_")[0], "Clinical scan")
    return FOLDER_KIND.get(folder, folder)


def norm_text(s: str) -> str:
    s = re.sub(r"[|#*_`>~\-]+", " ", s)  # markdown / table symbols in the reference text
    return re.sub(r"\s+", " ", s).strip().lower()


def text_accuracy(raw: str | None, src: Path | None) -> float | None:
    """1 - character error rate against the dataset's correct text (.txt / .md next to the file), 0..100."""
    if src is None:
        return None
    ref = next((src.with_suffix(x) for x in (".txt", ".md") if src.with_suffix(x).is_file()), None)
    if ref is None:
        return None
    truth = norm_text(ref.read_text(encoding="utf-8"))
    if not truth:
        return None
    cer = Levenshtein.distance(norm_text(raw or ""), truth) / len(truth)
    return round(max(0.0, 1 - cer) * 100, 1)


def log_test(name: str, src: Path | None, r: httpx.Response, body: dict, seconds: float) -> None:
    ok = r.status_code == 200 and body.get("status") == "success"
    row = {"when": datetime.now().isoformat(timespec="seconds"), "file": name,
           "file_type": Path(name).suffix.lstrip(".").upper() or "?", "kind": kind_of(name, src),
           "seconds": round(seconds, 1), "http_status": r.status_code, "ok": ok,
           "error_code": None if ok else body.get("error_code"),
           "needs_review": r.headers.get("x-needs-review") == "true",
           "review_reasons": [x for x in r.headers.get("x-review-reasons", "").split(",") if x],
           "document_type": body.get("document_type"), "method": body.get("extraction_method"),
           "labs": len(body.get("labs") or []), "medications": len(body.get("medications") or []),
           "has_date": bool(body.get("report_date")), "has_organization": bool(body.get("organization")),
           "text_accuracy": text_accuracy(body.get("raw_text"), src) if ok else None}
    RESULTS.mkdir(exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def run_test(name: str, data: bytes, src: Path | None) -> JSONResponse:
    t0 = time.monotonic()
    try:
        r = httpx.post(f"{SERVICE}/api/v1/ai/ingest-upload", headers={"X-Internal-API-Key": internal_key()},
                       files={"file": (name, data)}, data={"document_id": Path(name).stem}, timeout=600)
    except httpx.HTTPError as e:
        raise HTTPException(502, f"The ingestion service is not reachable ({type(e).__name__}). Is it running?")
    body = r.json()
    log_test(name, src, r, body, time.monotonic() - t0)
    RESULTS.mkdir(exist_ok=True)
    stem = re.sub(r"[/:\\]", "_", Path(name).stem) or "upload"  # same name as your file (my_photo.jpg -> my_photo.json)
    out = RESULTS / f"{stem}.json"  # testing the same file again replaces its JSON
    out.write_text(json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8")
    # Keep a copy of the tested file next to its JSON, so the folder shows the document and its data together.
    # (Local tester only: the ingestion service itself still keeps nothing.)
    (RESULTS / f"{stem}{Path(name).suffix.lower()}").write_bytes(data)
    review = {"needs_review": r.headers.get("x-needs-review") == "true",
              "reasons": [x for x in r.headers.get("x-review-reasons", "").split(",") if x]}
    return JSONResponse({"saved_as": f"json_results/{out.name}", "http_status": r.status_code, "result": body,
                         "review": review})


@app.post("/api/test")
def test(file: UploadFile = File(...)) -> JSONResponse:
    name = Path(file.filename or "upload").name
    return run_test(name, file.file.read(), real_file(name))


@app.get("/compare")
def compare_page() -> FileResponse:
    return FileResponse(Path(__file__).with_name("compare.html"))


@app.get("/api/real-files")
def real_files() -> list[dict]:
    if not REAL.exists():
        return []
    return [{"path": str(p.relative_to(REAL)), "name": p.name, "kind": kind_of(p.name, p),
             "held": p.parent.name in HELD_FOLDERS}
            for p in sorted(REAL.rglob("*")) if p.is_file() and p.suffix.lower() in DOC_EXT]


@app.post("/api/test-real")
def test_real(path: str = Body(..., embed=True)) -> JSONResponse:
    src = (REAL / path).resolve()
    if not src.is_file() or REAL.resolve() not in src.parents or src.suffix.lower() not in DOC_EXT:
        raise HTTPException(404, "not a file in real_data_for_test/")
    return run_test(src.name, src.read_bytes(), src)


@app.get("/api/compare")
def compare_data() -> list[dict]:
    """The latest test of every file (testing a file again replaces its row)."""
    if not LOG.exists():
        return []
    latest: dict[str, dict] = {}
    for line in LOG.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            latest[row["file"]] = row
    return sorted(latest.values(), key=lambda x: x["when"])


@app.delete("/api/compare")
def compare_clear() -> dict:
    LOG.unlink(missing_ok=True)
    return {"cleared": True}


@app.get("/api/results")
def results() -> list[dict]:
    files = sorted(RESULTS.glob("*.json"), key=lambda f: f.stat().st_mtime, reverse=True) if RESULTS.exists() else []
    return [{"name": f.name, "bytes": f.stat().st_size} for f in files[:200]]


@app.get("/api/results/{name}")
def result(name: str) -> JSONResponse:
    f = RESULTS / Path(name).name
    if f.suffix != ".json" or not f.is_file():
        raise HTTPException(404, "not found")
    return JSONResponse({"saved_as": f"json_results/{f.name}", "http_status": None,
                         "result": json.loads(f.read_text(encoding="utf-8"))})
