"""FastAPI app: /health, POST /api/v1/ai/ingest-consultation-upload and /api/v1/ai/ingest-consultation.

Zero retention: the audio is held in memory for the call only (multipart spooling to disk is disabled up to the
body cap), never logged and never stored. Logs carry ids, counts, seconds, tokens and error codes.
"""

from __future__ import annotations

import hmac
import json
import logging
import re
import time
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, FastAPI, File, Form, Header, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.formparsers import MultiPartParser
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from medrec import consent as consent_rules
from medrec import launch
from scribe import __version__, logs
from scribe.audio import check
from scribe.config import Settings, get_settings
from scribe.errors import HTTP_STATUS_CODES, STATUS, ServiceError
from scribe.fetch import fetch_bytes, resolve_host
from scribe.pipeline import Options, build_providers, process
from scribe.providers import Http
from scribe.schemas import (
    ConsultationResponse,
    ConsultationURLRequest,
    ErrorResponse,
    HealthResponse,
)

_SAFE_ID = re.compile(r"^[A-Za-z0-9._-]{8,64}$")
API_KEY_HEADER = APIKeyHeader(name="X-Internal-API-Key", auto_error=False, description="Shared internal secret")
CONSENT_MESSAGE = ("Recording a visit needs the agreement of everyone recorded (doctor and patient). Confirm it with "
                   "consent_confirmed=true.")


class _TooLarge(Exception):
    pass


class RequestContext:
    """request_id, body-size cap, one access log line per request."""

    def __init__(self, app: ASGIApp, max_body_bytes: int) -> None:
        self.app = app
        self.max_body_bytes = max_body_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = dict(scope.get("headers", []))
        given = headers.get(b"x-request-id", b"").decode("latin-1")
        rid = given if _SAFE_ID.match(given) else str(uuid.uuid4())
        scope.setdefault("state", {})["request_id"] = rid
        t0 = time.perf_counter()
        status = {"code": 500}
        received = {"n": 0}

        async def send_wrapper(message: Message) -> None:
            if message["type"] == "http.response.start":
                status["code"] = message["status"]
                message["headers"] = [*message.get("headers", []), (b"x-request-id", rid.encode())]
            await send(message)

        async def receive_capped() -> Message:
            msg = await receive()
            if msg["type"] == "http.request":
                received["n"] += len(msg.get("body", b""))
                if received["n"] > self.max_body_bytes:
                    raise _TooLarge()
            return msg

        try:
            length = headers.get(b"content-length", b"")
            if length.isdigit() and int(length) > self.max_body_bytes:
                raise _TooLarge()
            await self.app(scope, receive_capped, send_wrapper)
        except _TooLarge:
            body = json.dumps({"status": "error", "error_code": "request_too_large",
                               "message": f"Request body exceeds {self.max_body_bytes // (1024 * 1024)} MB.",
                               "request_id": rid}).encode()
            await send_wrapper({"type": "http.response.start", "status": 413,
                                "headers": [(b"content-type", b"application/json"),
                                            (b"content-length", str(len(body)).encode())]})
            await send_wrapper({"type": "http.response.body", "body": body})
        finally:
            logs.event("request", request_id=rid, method=scope.get("method"), path=scope.get("path"),
                       status=status["code"], duration_ms=round((time.perf_counter() - t0) * 1000))


def require_internal_key(request: Request, given: str | None = Depends(API_KEY_HEADER)) -> None:
    settings: Settings = request.app.state.settings
    expected = settings.internal_api_key.get_secret_value() if settings.internal_api_key else ""
    ok = hmac.compare_digest((given or "").encode(), (expected or "\x00unset").encode())
    if not (ok and expected and given):
        raise ServiceError("unauthorized", "Missing or invalid X-Internal-API-Key.")


api = APIRouter(prefix="/api/v1/ai", dependencies=[Depends(require_internal_key)], tags=["scribe"])
ERRORS = {s: {"model": ErrorResponse} for s in (400, 401, 413, 415, 422, 500, 502, 503, 504)}
Lang = Literal["ar", "en", "auto"]


def patient_consent(value: str | None = Header(
        None, alias=consent_rules.HEADER,
        description="The patient's consent switches that are ON, e.g. 'store,ai,abroad'. The visit goes to AI "
                    "models: needs 'ai', plus 'abroad' while a provider is outside Saudi Arabia.")) -> frozenset[str]:
    try:
        return consent_rules.parse(value)
    except consent_rules.ConsentError as e:
        raise ServiceError("validation_error", str(e)) from None


def check_ai_consent(consent: frozenset[str], s: Settings) -> None:
    """Before the audio is read. Stand-in (mock) providers send nothing anywhere."""
    if all(p == "mock" for p in (s.stt_provider, s.llm_provider, s.audio_provider)):
        return
    missing = consent_rules.missing_for_ai(consent, s.ai_provider_abroad)
    if missing:
        raise ServiceError("ai_consent_required", consent_rules.message(missing))


def run(request: Request, data: bytes, opts: Options, consent: frozenset[str] = frozenset()) -> ConsultationResponse:
    s: Settings = request.app.state.settings
    check_ai_consent(consent, s)
    audio = check(data, "visit", s.max_audio_bytes)
    return process(audio, opts, s, request.app.state.providers, request.state.request_id)


@api.post("/ingest-consultation-upload", response_model=ConsultationResponse, responses=ERRORS,
          summary="Audio of a doctor visit (multipart) -> structured, checked JSON. For testing (Swagger /docs).")
def ingest_upload(
    request: Request,
    file: UploadFile = File(..., description="M4A, MP3, WAV, OGG/Opus, WebM, FLAC, AAC or AMR."),
    consent_confirmed: bool = Form(False, description="Everyone recorded agreed to the recording."),
    consultation_id: str | None = Form(None, max_length=128),
    language_hint: Lang = Form("auto"),
    summary_language: Lang = Form("auto", description="Language of the AI summary: ar, en, or auto."),
    include_transcript: bool = Form(True),
    approach: Literal["A", "B"] | None = Form(None, description="Only when SCRIBE_ALLOW_APPROACH_OVERRIDE=true."),
    consent: frozenset[str] = Depends(patient_consent),
) -> ConsultationResponse:
    if not consent_confirmed:
        raise ServiceError("consent_required", CONSENT_MESSAGE)
    data = file.file.read()  # in memory (spooling raised to the body cap in create_app)
    return run(request, data, Options(consultation_id, language_hint, summary_language, include_transcript, approach),
               consent)


@api.post("/ingest-consultation", response_model=ConsultationResponse, responses=ERRORS,
          summary="Production: audio from a pre-signed https URL on SCRIBE_ALLOWED_URL_HOSTS.")
def ingest_url(body: ConsultationURLRequest, request: Request,
               consent: frozenset[str] = Depends(patient_consent)) -> ConsultationResponse:
    if not body.consent_confirmed:
        raise ServiceError("consent_required", CONSENT_MESSAGE)
    s: Settings = request.app.state.settings
    check_ai_consent(consent, s)  # before the audio is even fetched
    data = request.app.state.fetch(body.audio_url, s)
    return run(request, data, Options(body.consultation_id, body.language_hint, body.summary_language,
                                      body.include_transcript, body.approach), consent)


def _error(request: Request, code: str, message: str, status: int | None = None) -> JSONResponse:
    rid = getattr(request.state, "request_id", "")
    return JSONResponse(status_code=status or STATUS[code],
                        content={"status": "error", "error_code": code, "message": message, "request_id": rid})


def create_app(settings: Settings | None = None, http: Http | None = None, anthropic_client: object = None) -> FastAPI:
    settings = settings or get_settings()
    logs.setup(settings.log_level)
    if settings.internal_api_key is None:
        logs.log.warning("event=config_warning INTERNAL_API_KEY is not set: every /api/v1/ai request returns 401")
    MultiPartParser.spool_max_size = max(MultiPartParser.spool_max_size, settings.max_body_bytes + 1)
    problems = launch.key_problems(settings.internal_api_key)
    if settings.stt_provider == "mock":
        problems.append("STT_PROVIDER is mock")
    if settings.llm_provider == "mock":
        problems.append("LLM_PROVIDER is mock")
    launch.check("scribe", problems)
    app = FastAPI(title="Visit Scribe", version=__version__, **launch.docs_kwargs(),
                  description="Feature 1: audio of a doctor visit -> structured JSON. Facts are copied with a quote "
                              "and checked against the transcript; the patient summary is written by AI and kept "
                              "apart. Needs consent_confirmed=true. Stores nothing.")
    app.state.settings = settings
    app.state.providers = build_providers(settings, http, anthropic_client)
    app.state.fetch = lambda url, s: fetch_bytes(url, s, resolver=resolve_host)
    app.add_middleware(RequestContext, max_body_bytes=settings.max_body_bytes)

    @app.exception_handler(ServiceError)
    async def _service_error(request: Request, exc: ServiceError) -> JSONResponse:
        logs.event("error", request_id=getattr(request.state, "request_id", ""), error_code=exc.error_code)
        return _error(request, exc.error_code, exc.message)

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return _error(request, HTTP_STATUS_CODES.get(exc.status_code, "invalid_request"), str(exc.detail),
                      exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def _validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        where = sorted({".".join(str(p) for p in e.get("loc", ())) for e in exc.errors()})
        return _error(request, "validation_error", f"Invalid request fields: {', '.join(where)[:500]}")

    @app.exception_handler(Exception)
    async def _unexpected(request: Request, exc: Exception) -> JSONResponse:
        logging.getLogger("scribe").error("event=unhandled_exception request_id=%s type=%s",
                                          getattr(request.state, "request_id", ""), type(exc).__name__)
        return _error(request, "internal_error", "Internal error; the visit was not processed.")

    @app.get("/health", response_model=HealthResponse, tags=["health"])
    def health() -> HealthResponse:
        return HealthResponse(version=__version__, approach=settings.approach, stt_provider=settings.stt_provider,
                              llm_provider=settings.llm_provider, audio_provider=settings.audio_provider)

    app.include_router(api)
    return app


def __getattr__(name: str) -> FastAPI:
    """`uvicorn scribe.main:app` builds the app on first use, so importing this module reads no settings."""
    if name == "app":
        globals()["app"] = create_app()
        return globals()["app"]
    raise AttributeError(name)
