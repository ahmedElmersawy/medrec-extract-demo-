"""The team test page as an installable web app (DEMO_PAGE=true): GET /demo and its manifest, service worker
and icons. Android can then list it in the Share menu ("Share to app"); a phone camera can scan pages.
The page holds no secret: the tester types the access code. Nothing here stores documents."""

from __future__ import annotations

import io
import json
import sys
from functools import lru_cache
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from pydantic import ValidationError

from app.security import require_internal_key

STATIC = Path(__file__).parent / "static"
CSP = ("default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; "
       "img-src 'self' blob:; manifest-src 'self'; worker-src 'self'; form-action 'self'; "
       "frame-ancestors 'none'; base-uri 'none'")
SAFE = {"X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store"}
SHARE_ACCEPT = ["application/pdf", "image/*", "application/json", "application/fhir+json", "application/zip",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ".pdf", ".jpg", ".jpeg", ".png", ".heic", ".webp", ".docx", ".json", ".zip"]
MANIFEST = {
    "name": "Medical Records (test)", "short_name": "MedRec test", "start_url": "/demo", "scope": "/demo",
    "display": "standalone", "background_color": "#f7f7f5", "theme_color": "#2457c5", "lang": "en",
    "icons": [{"src": "/demo/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
              {"src": "/demo/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}],
    "share_target": {"action": "/demo/share", "method": "POST", "enctype": "multipart/form-data",
                     "params": {"title": "title", "text": "text", "url": "url",
                                "files": [{"name": "files", "accept": SHARE_ACCEPT}]}},
}


@lru_cache
def icon(size: int) -> bytes:
    """A white medical cross on blue, drawn in code (no image files in the repo)."""
    from PIL import Image, ImageDraw

    im = Image.new("RGB", (size, size), "#2457c5")
    d = ImageDraw.Draw(im)
    arm, half = size * 0.13, size * 0.30  # inside the maskable safe zone
    c = size / 2
    d.rectangle((c - arm, c - half, c + arm, c + half), fill="white")
    d.rectangle((c - half, c - arm, c + half, c + arm), fill="white")
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def install(app: FastAPI) -> None:
    page = (STATIC / "demo.html").read_text(encoding="utf-8")
    worker = (STATIC / "sw.js").read_text(encoding="utf-8")

    @app.get("/demo", response_class=HTMLResponse, include_in_schema=False)
    def demo() -> HTMLResponse:
        return HTMLResponse(page, headers={"Content-Security-Policy": CSP, **SAFE})

    @app.get("/demo/manifest.webmanifest", include_in_schema=False)
    def manifest() -> JSONResponse:
        return JSONResponse(MANIFEST, media_type="application/manifest+json", headers=SAFE)

    @app.get("/demo/sw.js", include_in_schema=False)
    def service_worker() -> Response:
        return Response(worker, media_type="text/javascript", headers={**SAFE, "Service-Worker-Allowed": "/demo"})

    @app.get("/demo/icon-{size}.png", include_in_schema=False)
    def icons(size: int) -> Response:
        if size not in (192, 512):
            return Response(status_code=404)
        return Response(icon(size), media_type="image/png", headers={**SAFE, "Cache-Control": "max-age=86400"})

    @app.post("/demo/share", include_in_schema=False)
    def share_fallback() -> RedirectResponse:
        # Normally the service worker answers this; if it was not running, the shared file is dropped unread.
        return RedirectResponse("/demo?shared=0", status_code=303)

    sample = (STATIC / "sample-patient.json").read_bytes()

    @app.get("/demo/sample-patient.json", include_in_schema=False)
    def sample_patient() -> Response:
        return Response(sample, media_type="application/json", headers=SAFE)

    @app.post("/demo/build-record", include_in_schema=False, dependencies=[Depends(require_internal_key)])
    async def demo_build_record(request: Request) -> JSONResponse:
        """'My record' tab: runs Layer 1 (services/record) in this process, so the team can test layers 0 and 1
        together from one page. Production calls the record service itself (POST /api/v1/ai/build-record)."""
        rid = getattr(request.state, "request_id", "")

        def err(status: int, code: str, message: str) -> JSONResponse:
            return JSONResponse({"status": "error", "error_code": code, "message": message, "request_id": rid},
                                status_code=status, headers=SAFE)

        layer1 = _layer1()
        if layer1 is None:
            return err(503, "record_unavailable", "The patient-record service (layer 1) is not installed here.")
        build_record, BuildRecordRequest, RecordServiceError, RECORD_STATUS = layer1
        try:
            body = BuildRecordRequest.model_validate(json.loads(await request.body()))
        except (ValueError, ValidationError) as e:
            # Field locations only: never echo submitted values (they are medical data).
            where = sorted({".".join(map(str, x.get("loc", ()))) for x in e.errors()}) if isinstance(
                e, ValidationError) else ["body"]
            return err(422, "validation_error", f"Invalid request fields: {', '.join(where)[:300]}")
        try:
            rec = build_record(body, request_id=rid, max_documents=500, max_items=50_000)
        except RecordServiceError as e:
            return err(RECORD_STATUS[e.error_code], e.error_code, e.message)
        return JSONResponse(rec.model_dump(mode="json"), headers=SAFE)


@lru_cache
def _layer1():
    """Import the layer 1 builder; in the repo it sits next to this service (services/record)."""
    try:
        import record.build
    except ImportError:
        here = Path(__file__).resolve().parents[2] / "record"
        if not (here / "record" / "build.py").is_file():
            return None
        sys.path.append(str(here))
        try:
            import record.build  # noqa: F401
        except ImportError:
            return None
    from record.build import build_record
    from record.errors import STATUS, ServiceError
    from record.schemas import BuildRecordRequest

    return build_record, BuildRecordRequest, ServiceError, STATUS
