"""FastAPI app: /health and POST /api/v1/ai/translate-report.

Zero retention: nothing is written to disk or cached; the request and the answer live only in memory
for the duration of the call. Logs carry ids, counts and timings only.
"""

from __future__ import annotations

import hmac
import json
import logging
import re
import time
import uuid

from fastapi import APIRouter, Depends, FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from medrec import consent as consent_rules
from medrec import launch
from translator import __version__, logs
from translator.config import Settings, get_settings
from translator.errors import HTTP_STATUS_CODES, STATUS, ProviderFailed, ServiceError
from translator.llm import build_explainer
from translator.llm.base import Explainer
from translator.schemas import ErrorResponse, HealthResponse, TranslateRequest, TranslateResponse
from translator.translate import translate

_SAFE_ID = re.compile(r"^[A-Za-z0-9._-]{8,64}$")
API_KEY_HEADER = APIKeyHeader(name="X-Internal-API-Key", auto_error=False, description="Shared internal secret")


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

        async def send_wrapper(message: Message) -> None:
            if message["type"] == "http.response.start":
                status["code"] = message["status"]
                message["headers"] = [*message.get("headers", []), (b"x-request-id", rid.encode())]
            await send(message)

        received = {"n": 0}

        async def receive_capped() -> Message:
            msg = await receive()
            if msg["type"] == "http.request":
                received["n"] += len(msg.get("body", b""))
                if received["n"] > self.max_body_bytes:
                    raise _TooLarge()
            return msg

        try:
            length = headers.get(b"content-length", b"")
            if (length.isdigit() and int(length) > self.max_body_bytes):
                raise _TooLarge()
            await self.app(scope, receive_capped, send_wrapper)
        except _TooLarge:
            body = json.dumps({"status": "error", "error_code": "request_too_large",
                               "message": f"Request body exceeds {self.max_body_bytes // 1024} KB.",
                               "request_id": rid}).encode()
            await send_wrapper({"type": "http.response.start", "status": 413,
                                "headers": [(b"content-type", b"application/json"),
                                            (b"content-length", str(len(body)).encode())]})
            await send_wrapper({"type": "http.response.body", "body": body})
        finally:
            logs.event("request", request_id=rid, method=scope.get("method"), path=scope.get("path"),
                       status=status["code"], duration_ms=round((time.perf_counter() - t0) * 1000))


class _TooLarge(Exception):
    pass


def require_internal_key(request: Request, given: str | None = Depends(API_KEY_HEADER)) -> None:
    settings: Settings = request.app.state.settings
    expected = settings.internal_api_key.get_secret_value() if settings.internal_api_key else ""
    ok = hmac.compare_digest((given or "").encode(), (expected or "\x00unset").encode())
    if not (ok and expected and given):
        raise ServiceError("unauthorized", "Missing or invalid X-Internal-API-Key.")


class NoConsent(Explainer):
    """Stands in for the model when the patient has not agreed: nothing is sent, the answer has no AI text."""

    def __init__(self, inner: Explainer) -> None:
        self.name, self.model = inner.name, inner.model

    def explain(self, items, language):
        raise ProviderFailed("no_patient_consent")


api = APIRouter(prefix="/api/v1/ai", dependencies=[Depends(require_internal_key)])


@api.post("/translate-report", response_model=TranslateResponse, tags=["translator"],
          responses={s: {"model": ErrorResponse} for s in (400, 401, 413, 422, 500)})
def translate_report(body: TranslateRequest, request: Request,
                     consent: str | None = Header(None, alias=consent_rules.HEADER, description=(
                         "The patient's consent switches that are ON, e.g. 'store,ai,abroad'. AI explanations "
                         "need 'ai' (and 'abroad' while the provider is outside Saudi Arabia)."))) -> TranslateResponse:
    settings: Settings = request.app.state.settings
    explainer: Explainer = request.app.state.explainer
    try:
        given = consent_rules.parse(consent)
    except consent_rules.ConsentError as e:
        raise ServiceError("validation_error", str(e)) from None
    if explainer.name != "mock" and consent_rules.missing_for_ai(given, settings.ai_provider_abroad):
        explainer = NoConsent(explainer)
    rid = request.state.request_id
    t0 = time.perf_counter()
    resp, stats = translate(body, explainer, rid, max_labs=settings.max_labs, max_meds=settings.max_medications)
    logs.event("translated", request_id=rid, provider=explainer.name, model=resp.model.model,
               language=body.language, n_labs=len(resp.labs), n_meds=len(resp.medications),
               n_explained=stats.explained, n_rejected=stats.rejected, input_tokens=stats.input_tokens,
               output_tokens=stats.output_tokens, duration_ms=round((time.perf_counter() - t0) * 1000))
    return resp


def _error(request: Request, code: str, message: str, status: int | None = None) -> JSONResponse:
    rid = getattr(request.state, "request_id", "")
    return JSONResponse(status_code=status or STATUS[code],
                        content={"status": "error", "error_code": code, "message": message, "request_id": rid})


def create_app(settings: Settings | None = None, explainer: Explainer | None = None) -> FastAPI:
    settings = settings or get_settings()
    logs.setup(settings.log_level)
    built, fell_back = build_explainer(settings)
    if fell_back:
        logs.log.warning("event=config_warning no API key for LLM_PROVIDER=%s: using the mock explainer",
                         settings.llm_provider)
    if settings.internal_api_key is None:
        logs.log.warning("event=config_warning INTERNAL_API_KEY is not set: every /api/v1/ai request returns 401")

    problems = launch.key_problems(settings.internal_api_key)
    if settings.llm_provider == "mock" or fell_back:
        problems.append("LLM_PROVIDER is mock or has no API key")
    launch.check("translator", problems)
    app = FastAPI(title="Plain-Language Report Translator", version=__version__, **launch.docs_kwargs(),
                  description="Layer 1: explains Layer 0 lab results and medicines in plain Arabic or English. "
                              "Positions against the printed range are computed by code; AI text is general, "
                              "labelled, and linked to its source item. No diagnosis, no treatment advice.")
    app.state.settings = settings
    app.state.explainer = explainer or built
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
        # Field locations only: never echo submitted values (they are medical data).
        where = sorted({".".join(str(p) for p in e.get("loc", ())) for e in exc.errors()})
        return _error(request, "validation_error", f"Invalid request fields: {', '.join(where)[:500]}")

    @app.exception_handler(Exception)
    async def _unexpected(request: Request, exc: Exception) -> JSONResponse:
        logging.getLogger("translator").error("event=unhandled_exception request_id=%s type=%s",
                                              getattr(request.state, "request_id", ""), type(exc).__name__)
        return _error(request, "internal_error", "Internal error; the report was not translated.")

    @app.get("/health", response_model=HealthResponse, tags=["health"])
    def health() -> HealthResponse:
        e: Explainer = app.state.explainer
        return HealthResponse(version=__version__, provider=e.name, model=e.model, provider_fallback_to_mock=fell_back)

    app.include_router(api)
    return app


def __getattr__(name: str) -> FastAPI:
    """`uvicorn translator.main:app` builds the app on first use, so importing this module reads no settings."""
    if name == "app":
        globals()["app"] = create_app()
        return globals()["app"]
    raise AttributeError(name)
