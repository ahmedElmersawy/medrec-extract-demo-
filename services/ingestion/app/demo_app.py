"""The team test page as an installable web app (DEMO_PAGE=true): GET /demo and its manifest, service worker
and icons. Android can then list it in the Share menu ("Share to app"); a phone camera can scan pages.
The page holds no secret: the tester types the access code. Nothing here stores documents."""

from __future__ import annotations

import io
import json
import os
import sys
import time
from functools import lru_cache
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from app.errors import ServiceError as AppServiceError
from app.pipeline import process_document_pipeline
from app.security import require_internal_key

STATIC = Path(__file__).parent / "static"
CSP = ("default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; "
       "img-src 'self' blob:; media-src 'self' blob:; manifest-src 'self'; worker-src 'self'; form-action 'self'; "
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

    # Six more made-up patients with whole records (3 US, 3 Saudi), from tools/make_test_patients.py.
    patients = {f.stem: f.read_bytes() for f in sorted((STATIC / "patients").glob("*.json"))}

    @app.get("/demo/patients/{name}.json", include_in_schema=False)
    def test_patient(name: str) -> Response:
        if name not in patients:
            return Response(status_code=404)
        return Response(patients[name], media_type="application/json", headers=SAFE)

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

    @app.post("/demo/patient-summary", include_in_schema=False, dependencies=[Depends(require_internal_key)])
    async def demo_patient_summary(request: Request) -> Response:
        """'My record' tab: the record as one FHIR patient summary (layer 1, in this process). Production calls
        POST /api/v1/ai/patient-summary on the record service. Name and birth date are never sent from this page."""
        rid = getattr(request.state, "request_id", "")

        def err(status: int, code: str, message: str) -> JSONResponse:
            return JSONResponse({"status": "error", "error_code": code, "message": message, "request_id": rid},
                                status_code=status, headers=SAFE)

        layer1 = _layer1()
        if layer1 is None:
            return err(503, "record_unavailable", "The patient-record service (layer 1) is not installed here.")
        build_record, BuildRecordRequest, RecordServiceError, RECORD_STATUS = layer1
        from record.ips import build_summary, dumps

        try:
            body = BuildRecordRequest.model_validate(json.loads(await request.body()))
        except (ValueError, ValidationError) as e:
            where = sorted({".".join(map(str, x.get("loc", ()))) for x in e.errors()}) if isinstance(
                e, ValidationError) else ["body"]
            return err(422, "validation_error", f"Invalid request fields: {', '.join(where)[:300]}")
        try:
            rec = build_record(body, request_id=rid, max_documents=500, max_items=50_000)
        except RecordServiceError as e:
            return err(RECORD_STATUS[e.error_code], e.error_code, e.message)
        bundle, skipped = build_summary(rec, None)
        return Response(dumps(bundle), media_type="application/fhir+json", headers={
            **SAFE, "X-Summary-Skipped": ",".join(f"{k}={v}" for k, v in skipped.items() if v) or "none"})

    @app.post("/demo/visit-brief", include_in_schema=False, dependencies=[Depends(require_internal_key)])
    async def demo_visit_brief(request: Request) -> JSONResponse:
        """'Prepare for my visit' tab: Layer 1 then Layer 2 (services/brief) in this process. Body: the reports
        (as for /demo/build-record) plus patient, visits and options. Production calls the brief service itself
        (POST /api/v1/ai/visit-brief) with the stored record."""
        rid = getattr(request.state, "request_id", "")

        def err(status: int, code: str, message: str) -> JSONResponse:
            return JSONResponse({"status": "error", "error_code": code, "message": message, "request_id": rid},
                                status_code=status, headers=SAFE)

        layer1, layer2 = _layer1(), _brief()
        if layer1 is None or layer2 is None:
            return err(503, "brief_unavailable", "The record or visit-brief service (layers 1, 2) is not installed "
                                                 "here.")
        build_record, BuildRecordRequest, RecordServiceError, RECORD_STATUS = layer1
        make_brief, VisitBriefRequest, BriefServiceError, settings = layer2
        try:
            raw = json.loads(await request.body())
            docs = BuildRecordRequest.model_validate({"documents": raw.get("documents")})
            rec = build_record(docs, request_id=rid, max_documents=500, max_items=50_000)
            body = VisitBriefRequest.model_validate({"record": rec.model_dump(mode="json"),
                                                     "patient": raw.get("patient") or {},
                                                     "visits": raw.get("visits") or [],
                                                     "options": raw.get("options") or {}})
            out = make_brief(body, settings, rid, frozenset({"store", "ai", "abroad"}))  # team test page
        except (ValueError, ValidationError, AttributeError) as e:
            where = sorted({".".join(map(str, x.get("loc", ()))) for x in e.errors()}) if isinstance(
                e, ValidationError) else ["body"]
            return err(422, "validation_error", f"Invalid request fields: {', '.join(where)[:300]}")
        except RecordServiceError as e:
            return err(RECORD_STATUS[e.error_code], e.error_code, e.message)
        except BriefServiceError as e:
            return err(e.http_status, e.error_code, e.message)
        return JSONResponse(out.model_dump(mode="json"), headers=SAFE)

    install_scribe(app)
    install_assistant(app)


DEMO_USER = "demo-user"  # the test page has one patient: the reports in this browser tab


def install_assistant(app: FastAPI) -> None:
    """'Ask about my record' tab: Feature 2 (services/assistant) in this process, with its own ASSISTANT_* settings
    (stand-in models unless set). The browser tab plays the backend: it keeps each report's page chunks and sends
    them back with every question. Production: the backend stores the chunks, searches them itself and calls
    POST /api/v1/ai/chat on the assistant service."""

    def err(rid: str, status: int, code: str, message: str) -> JSONResponse:
        return JSONResponse({"status": "error", "error_code": code, "message": message, "request_id": rid},
                            status_code=status, headers=SAFE)

    def fields(e: Exception) -> str:
        where = sorted({".".join(map(str, x.get("loc", ()))) for x in e.errors()}) if isinstance(
            e, ValidationError) else ["body"]
        return f"Invalid request fields: {', '.join(where)[:300]}"

    @app.post("/demo/index-pages", include_in_schema=False, dependencies=[Depends(require_internal_key)])
    async def demo_index_pages(request: Request) -> JSONResponse:
        rid = getattr(request.state, "request_id", "")
        a = _assistant()
        if a is None:
            return err(rid, 503, "assistant_unavailable", "The health assistant (feature 2) is not installed here.")
        try:
            raw = json.loads(await request.body())
            body = a["IndexPagesRequest"].model_validate({**raw, "user_id": DEMO_USER})
            out = a["rag"].index_document(body, a["settings"], a["embedder"], rid)
        except (ValueError, ValidationError, TypeError) as e:
            return err(rid, 422, "validation_error", fields(e))
        except a["ServiceError"] as e:
            return err(rid, e.http_status, e.error_code, e.message)
        return JSONResponse(out.model_dump(mode="json"), headers=SAFE)

    @app.post("/demo/ask", include_in_schema=False, dependencies=[Depends(require_internal_key)])
    async def demo_ask(request: Request) -> JSONResponse:
        """Body: question, language, history, documents (as for /demo/build-record) and chunks (from
        /demo/index-pages). Layer 1 builds the record, the question is embedded, the chunks ranked, the best 5 sent
        to the chat as passages. Answers carry `search` (which pages were sent, with scores) for the testers."""
        rid = getattr(request.state, "request_id", "")
        a, layer1 = _assistant(), _layer1()
        if a is None or layer1 is None:
            return err(rid, 503, "assistant_unavailable", "The health assistant (feature 2) or the record service "
                                                          "(layer 1) is not installed here.")
        build_record, BuildRecordRequest, RecordServiceError, RECORD_STATUS = layer1
        t0 = time.perf_counter()
        try:
            raw = json.loads(await request.body())
            rec = build_record(BuildRecordRequest.model_validate({"documents": raw.get("documents")}),
                               request_id=rid, max_documents=500, max_items=50_000)
            chunks = [a["Passage"].model_validate({**c, "user_id": DEMO_USER}) for c in raw.get("chunks") or []]
            vectors = [c.get("embedding") for c in raw.get("chunks") or []]
            embedder = a["embedder"]
            if any(not isinstance(v, list) or len(v) != embedder.dims for v in vectors) or len(chunks) > 3000:
                return err(rid, 422, "validation_error", "Chunks are from another embedding model: clear My "
                                                         "record and add the reports again.")
            question = str(raw.get("question") or "")[:500]
            ranked = []
            if chunks and question.strip():
                qvec = a["rag"].embed_question(question, embedder, rid)
                ranked = a["rank"](question, qvec, [{"text": c.text, "embedding": v} for c, v in
                                                    zip(chunks, vectors, strict=True)], min_score=embedder.min_score)
            req = a["ChatRequest"].model_validate({
                "question": question, "language": raw.get("language"), "history": raw.get("history") or [],
                "record": rec.model_dump(mode="json"), "user_id": DEMO_USER,
                "passages": [chunks[h.index].model_dump() for h in ranked]})
            # Team test page, test documents only: every consent switch is on (as for the brief).
            out, st = a["chat"](req, a["answerer"], rid, max_facts=a["settings"].max_facts, consent_ok=True)
        except (ValueError, ValidationError, TypeError, AttributeError) as e:
            return err(rid, 422, "validation_error", fields(e))
        except RecordServiceError as e:
            return err(rid, RECORD_STATUS[e.error_code], e.error_code, e.message)
        except a["ServiceError"] as e:
            return err(rid, e.http_status, e.error_code, e.message)
        data = out.model_dump(mode="json")
        data["search"] = [{"chunk_id": chunks[h.index].chunk_id, "document_id": chunks[h.index].document_id,
                           "page": chunks[h.index].page, "score": h.score} for h in ranked]
        data["seconds"] = round(time.perf_counter() - t0, 2)
        data["n_facts"] = st.n_facts
        return JSONResponse(data, headers=SAFE)

    @app.post("/demo/summary", include_in_schema=False, dependencies=[Depends(require_internal_key)])
    async def demo_summary(request: Request) -> JSONResponse:
        """Body: language and documents (as for /demo/build-record). Layer 1 builds the record; the assistant
        summarises it (POST /api/v1/ai/record-summary in production)."""
        rid = getattr(request.state, "request_id", "")
        a, layer1 = _assistant(), _layer1()
        if a is None or layer1 is None:
            return err(rid, 503, "assistant_unavailable", "The health assistant (feature 2) or the record service "
                                                          "(layer 1) is not installed here.")
        build_record, BuildRecordRequest, RecordServiceError, RECORD_STATUS = layer1
        t0 = time.perf_counter()
        try:
            raw = json.loads(await request.body())
            docs = raw.get("documents") or []
            rec = build_record(BuildRecordRequest.model_validate({"documents": docs}), request_id=rid,
                               max_documents=500, max_items=50_000).model_dump(mode="json") if docs else {}
            req = a["RecordSummaryRequest"].model_validate({"language": raw.get("language"), "record": rec})
            # Team test page, test documents only: every consent switch is on (as for the chat).
            out, st = a["summarize"](req, a["answerer"], rid, consent_ok=True)
        except (ValueError, ValidationError, TypeError, AttributeError) as e:
            return err(rid, 422, "validation_error", fields(e))
        except RecordServiceError as e:
            return err(rid, RECORD_STATUS[e.error_code], e.error_code, e.message)
        data = out.model_dump(mode="json")
        data["seconds"] = round(time.perf_counter() - t0, 2)
        data["n_facts"] = st.n_facts
        data["reason"] = st.reason  # why the summary was written by code, for the testers (never text)
        return JSONResponse(data, headers=SAFE)


@lru_cache
def _assistant() -> dict | None:
    """Import Feature 2; in the repo it sits next to this service (services/assistant). Settings come from
    ASSISTANT_LLM_PROVIDER / ASSISTANT_LLM_MODEL / ASSISTANT_EMBED_PROVIDER (default: stand-ins) and GEMINI_API_KEY."""
    try:
        import assistant.chat
    except ImportError:
        here = Path(__file__).resolve().parents[2] / "assistant"
        if not (here / "assistant" / "chat.py").is_file():
            return None
        sys.path.append(str(here))
        try:
            import assistant.chat  # noqa: F401
        except ImportError:
            return None
    from assistant import logs as assistant_logs
    from assistant import rag
    from assistant.chat import chat
    from assistant.config import Settings
    from assistant.embed import build_embedder
    from assistant.errors import ServiceError
    from assistant.llm import build_answerer
    from assistant.schemas import ChatRequest, IndexPagesRequest, Passage, RecordSummaryRequest
    from assistant.search import rank
    from assistant.summary import summarize

    settings = Settings(_env_file=None, llm_provider=os.environ.get("ASSISTANT_LLM_PROVIDER", "mock"),
                        llm_model=os.environ.get("ASSISTANT_LLM_MODEL") or None,
                        embed_provider=os.environ.get("ASSISTANT_EMBED_PROVIDER", "mock"),
                        gemini_api_key=os.environ.get("GEMINI_API_KEY") or None)
    # The assistant's own events (value_mismatch among them: reason and kind only) go to this server's log too.
    assistant_logs.setup(settings.log_level)
    answerer, _ = build_answerer(settings)
    embedder, _ = build_embedder(settings)
    return {"rag": rag, "chat": chat, "rank": rank, "settings": settings, "answerer": answerer, "embedder": embedder,
            "ServiceError": ServiceError, "ChatRequest": ChatRequest, "IndexPagesRequest": IndexPagesRequest,
            "Passage": Passage, "summarize": summarize, "RecordSummaryRequest": RecordSummaryRequest}


def install_scribe(app: FastAPI) -> None:
    """'Record a visit' tab: runs the Feature 1 scribe (services/scribe) in this process with its own SCRIBE_*
    settings (stand-in models unless keys are set). Production calls the scribe service itself."""

    @app.post("/demo/scribe", include_in_schema=False, dependencies=[Depends(require_internal_key)])
    def demo_scribe(request: Request, file: UploadFile = File(...), consent_confirmed: bool = Form(False),
                    summary_language: str = Form("auto"), language_hint: str = Form("auto"),
                    approach: str | None = Form(None)) -> JSONResponse:
        rid = getattr(request.state, "request_id", "")
        sc = _scribe()
        if sc is None:
            return JSONResponse({"status": "error", "error_code": "scribe_unavailable", "request_id": rid,
                                 "message": "The visit scribe (feature 1) is not installed here."}, status_code=503,
                                headers=SAFE)
        check, Options, process, ScribeError, settings, providers = sc
        try:
            if not consent_confirmed:
                raise ScribeError("consent_required", "Tick the box: everyone recorded agreed to the recording.")
            opts = Options(None, language_hint if language_hint in ("ar", "en", "auto") else "auto",
                           summary_language if summary_language in ("ar", "en", "auto") else "auto", True,
                           approach if approach in ("A", "B") else None)
            res = process(check(file.file.read(), "visit", settings.max_audio_bytes), opts, settings, providers, rid)
        except ScribeError as e:
            return JSONResponse({"status": "error", "error_code": e.error_code, "message": e.message,
                                 "request_id": rid}, status_code=e.http_status, headers=SAFE)
        return JSONResponse(res.model_dump(mode="json"), headers=SAFE)

    # ---------- "Connect a hospital" tab: US record connection (services/connect) ----------
    # The test page plays the backend: it keeps the sign-in state for 10 minutes, uses the token once to read the
    # record, runs each piece through Layer 0 (FHIR, no model) and forgets the token. The result waits in memory
    # (10 minutes at most, deleted when read) because the patient signs in in another window.
    pending: dict[str, dict] = {}
    ready: dict[str, dict] = {}

    def _expire() -> None:
        now = time.monotonic()
        for d in (pending, ready):
            for k in [k for k, v in d.items() if now - v["t"] > 600]:
                d.pop(k, None)

    def _callback_url(request: Request) -> str:
        proto = request.headers.get("x-forwarded-proto", request.url.scheme)
        return f"{proto}://{request.headers.get('host', request.url.netloc)}/demo/connect/callback"

    def _cerr(rid: str, status: int, code: str, message: str) -> JSONResponse:
        return JSONResponse({"status": "error", "error_code": code, "message": message, "request_id": rid},
                            status_code=status, headers=SAFE)

    @app.get("/demo/connect/providers", include_in_schema=False, dependencies=[Depends(require_internal_key)])
    def demo_connect_providers(request: Request, q: str = "") -> JSONResponse:
        rid = getattr(request.state, "request_id", "")
        cn = _connect()
        if cn is None:
            return _cerr(rid, 503, "connect_unavailable", "The record connection service is not installed here.")
        rows = cn["directory"].search(q[:100], limit=25)
        return JSONResponse({"directory_built": cn["directory"].built, "providers": [
            {"provider_id": p.provider_id, "name": p.name, "vendor_name": cn["names"].get(p.vendor, p.vendor),
             "states": list(p.states), "matched_place": m, "test_only": p.test_only,
             "available": bool(cn["settings"].client_id(p.vendor))} for p, m in rows]}, headers=SAFE)

    @app.post("/demo/connect/start", include_in_schema=False, dependencies=[Depends(require_internal_key)])
    async def demo_connect_start(request: Request) -> JSONResponse:
        rid = getattr(request.state, "request_id", "")
        cn = _connect()
        if cn is None:
            return _cerr(rid, 503, "connect_unavailable", "The record connection service is not installed here.")
        _expire()
        try:
            pid = str((json.loads(await request.body()) or {}).get("provider_id", ""))[:48]
        except ValueError:
            pid = ""
        p = cn["directory"].get(pid)
        cid = cn["settings"].client_id(p.vendor) if p else None
        if p is None or not cid:
            return _cerr(rid, 404, "unknown_provider", "That health system cannot be connected here.")
        redirect = _callback_url(request)
        try:
            out = await run_in_threadpool(cn["smart"].authorize_url, p, cid, redirect)
        except cn["error"] as e:
            return _cerr(rid, e.http_status, e.error_code, e.message)
        pending[out["state"]] = {"t": time.monotonic(), "provider_id": pid, "verifier": out["code_verifier"],
                                 "redirect": redirect}
        return JSONResponse({"authorize_url": out["authorize_url"], "state": out["state"]}, headers=SAFE)

    @app.get("/demo/connect/callback", include_in_schema=False, response_class=HTMLResponse)
    def demo_connect_callback(request: Request, state: str = "", code: str = "", error: str = "") -> HTMLResponse:
        """Where the hospital sends the patient back. No access code here (a browser redirect cannot carry one):
        only a state value this server handed out in the last 10 minutes is accepted, once."""
        _expire()
        job = pending.pop(state[:200], None)
        cn = _connect()
        msg = "Connected. You can close this window and go back to the test page."
        if job is None or cn is None:
            msg = "This sign-in link has expired or was already used. Close this window and try again."
        elif error or not code:
            ready[state] = {"t": time.monotonic(), "error": "The sign-in was cancelled or refused."}
            msg = "The sign-in was cancelled or refused. You can close this window."
        else:
            ready[state] = {"t": time.monotonic(), **_connect_run(cn, request, job, code[:4096])}
            if ready[state].get("error"):
                msg = "The connection did not work. You can close this window; the test page says why."
        html = ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'>"
                "<title>Connect</title><body style='font:16px system-ui;padding:2rem;max-width:30rem'>"
                f"<p>{msg}</p><script>setTimeout(()=>window.close(),1500)</script>")
        return HTMLResponse(html, headers={"Content-Security-Policy": CSP, **SAFE})

    @app.post("/demo/connect/result", include_in_schema=False, dependencies=[Depends(require_internal_key)])
    async def demo_connect_result(request: Request) -> JSONResponse:
        rid = getattr(request.state, "request_id", "")
        try:
            state = str((json.loads(await request.body()) or {}).get("state", ""))[:200]
        except ValueError:
            state = ""
        _expire()
        if state in pending:
            return JSONResponse({"status": "waiting"}, headers=SAFE)
        res = ready.pop(state, None)
        if res is None:
            return _cerr(rid, 404, "not_found", "No connection is waiting with that state (expired after 10 "
                                                "minutes).")
        res.pop("t", None)
        return JSONResponse({"status": "error" if res.get("error") else "done", **res}, headers=SAFE)

    def _connect_run(cn: dict, request: Request, job: dict, code: str) -> dict:
        """Token -> read -> split -> Layer 0 for every piece. The token is used here and then dropped."""
        p = cn["directory"].get(job["provider_id"])
        cid = cn["settings"].client_id(p.vendor)
        st = request.app.state
        try:
            tok, how = cn["smart"].exchange(p, cid, code, job["verifier"], job["redirect"])
            patient = tok.get("patient")
            if not isinstance(patient, str) or not patient:
                return {"error": "The hospital did not say which patient record was shared."}
            resources, skipped, _ = cn["reader"].read(p, str(tok["access_token"]), patient, None)
        except cn["error"] as e:
            return {"error": e.message}
        documents, attachments = cn["group"](p, resources)
        docs, failed = [], 0
        for d in documents:
            try:
                out = process_document_pipeline(json.dumps(d["bundle"]).encode(), settings=st.settings,
                                                provider=st.provider, choice=st.choice,
                                                request_id=getattr(request.state, "request_id", ""),
                                                document_id=d["document_id"], include_raw_text=False,
                                                consent=frozenset({"store", "ai", "abroad"}))
            except AppServiceError:
                failed += 1
                continue
            needs = out.needs_review if hasattr(out, "needs_review") else out._review[0]
            label = f"{p.name}: {d['title']}" + (f" ({d['date']})" if d["date"] else "")
            docs.append({"document_id": d["document_id"], "label": label, "needs_review": needs,
                         "extraction": out.model_dump(mode="json", by_alias=True)})
        return {"provider": p.name, "documents": docs, "not_read": failed, "skipped": skipped,
                "files": [{"title": a["title"], "date": a["date"], "content_type": a["content_type"],
                           "layer0_reads": a["layer0_reads"]} for a in attachments],
                "has_refresh_token": bool(tok.get("refresh_token")), "client_auth": how}


@lru_cache
def _connect():
    """Import the US record connection (services/connect) for the test page. Client ids, key and hospital list
    come from the same CONNECT_* settings as the service; the hospital list defaults to build/ in the repo."""
    root = Path(__file__).resolve().parents[3]
    try:
        import connect.smart
    except ImportError:
        here = root / "services" / "connect"
        if not (here / "connect" / "smart.py").is_file():
            return None
        sys.path.append(str(here))
        try:
            import connect.smart  # noqa: F401
        except ImportError:
            return None
    from connect.config import Settings
    from connect.directory import VENDOR_NAMES, Directory
    from connect.errors import ServiceError
    from connect.fetch import Reader, group
    from connect.http import Http
    from connect.smart import Signer, Smart

    settings = Settings()
    path = settings.connect_directory_path or str(root / "build" / "connect_directory.json.gz")
    directory = Directory.load(path if Path(path).is_file() else None, include_test=True)
    signer = None
    if settings.connect_private_key_pem is not None:
        signer = Signer(settings.connect_private_key_pem.get_secret_value(), settings.connect_key_id)
    http = Http(settings.connect_timeout_seconds)
    return {"settings": settings, "directory": directory, "smart": Smart(http, signer), "names": VENDOR_NAMES,
            "reader": Reader(http, settings.connect_max_pages, settings.connect_max_resources), "group": group,
            "error": ServiceError}


@lru_cache
def _scribe():
    """Import the scribe; in the repo it sits next to this service (services/scribe)."""
    here = Path(__file__).resolve().parents[2] / "scribe"
    try:
        import scribe.pipeline
    except ImportError:
        if not (here / "scribe" / "pipeline.py").is_file():
            return None
        sys.path.append(str(here))
        try:
            import scribe.pipeline  # noqa: F401
        except ImportError:
            return None
    from scribe.audio import check
    from scribe.config import Settings
    from scribe.errors import ServiceError
    from scribe.pipeline import Options, build_providers, process

    settings = Settings(allow_approach_override=True)
    return check, Options, process, ServiceError, settings, build_providers(settings)


@lru_cache
def _brief():
    """Import the layer 2 brief; in the repo it sits next to this service (services/brief). Needs the 'brief' extra
    (reportlab, arabic-reshaper, python-bidi). Uses its own BRIEF_* settings (translation off unless set)."""
    try:
        import brief.main
    except ImportError:
        here = Path(__file__).resolve().parents[2] / "brief"
        if not (here / "brief" / "main.py").is_file():
            return None
        sys.path.append(str(here))
        try:
            import brief.main  # noqa: F401
        except ImportError:
            return None
    from brief.config import Settings
    from brief.errors import ServiceError
    from brief.main import make_brief
    from brief.schemas import VisitBriefRequest

    return make_brief, VisitBriefRequest, ServiceError, Settings()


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
