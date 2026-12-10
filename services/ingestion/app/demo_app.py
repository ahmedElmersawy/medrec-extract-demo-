"""The team test page as an installable web app (DEMO_PAGE=true): GET /demo and its manifest, service worker
and icons. Android can then list it in the Share menu ("Share to app"); a phone camera can scan pages.
The page holds no secret: the tester types the access code. Nothing here stores documents."""

from __future__ import annotations

import io
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response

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
