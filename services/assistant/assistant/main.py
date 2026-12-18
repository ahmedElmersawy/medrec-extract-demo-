"""FastAPI app: /health, POST /api/v1/ai/chat, /api/v1/ai/record-summary, /api/v1/ai/rag/index-pages and
/api/v1/ai/rag/embed-query.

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

from assistant import __version__, logs, rag
from assistant.chat import chat
from assistant.config import Settings, get_settings
from assistant.embed import Embedder, build_embedder
from assistant.errors import HTTP_STATUS_CODES, STATUS, ServiceError
from assistant.llm import build_answerer
from assistant.llm.base import Answerer
from assistant.schemas import (
    ChatRequest,
    ChatResponse,
    EmbedQueryRequest,
    EmbedQueryResponse,
    ErrorResponse,
    HealthResponse,
    IndexPagesRequest,
    IndexPagesResponse,
    RecordSummaryRequest,
    RecordSummaryResponse,
)
from assistant.summary import summarize
from medrec import consent as consent_rules
from medrec import launch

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


api = APIRouter(prefix="/api/v1/ai", dependencies=[Depends(require_internal_key)])


@api.post("/chat", response_model=ChatResponse, tags=["assistant"],
          responses={s: {"model": ErrorResponse} for s in (400, 401, 413, 422, 500)})
def chat_endpoint(body: ChatRequest, request: Request,
                  consent: str | None = Header(None, alias=consent_rules.HEADER, description=(
                      "The patient's consent switches that are ON, e.g. 'store,ai,abroad'. An AI answer needs "
                      "'ai' (and 'abroad' while the provider is outside the patient's country)."))) -> ChatResponse:
    settings: Settings = request.app.state.settings
    answerer: Answerer = request.app.state.answerer
    try:
        given = consent_rules.parse(consent)
    except consent_rules.ConsentError as e:
        raise ServiceError("validation_error", str(e)) from None
    consent_ok = answerer.name == "mock" or not consent_rules.missing_for_ai(given, settings.ai_provider_abroad)
    rid = request.state.request_id
    t0 = time.perf_counter()
    resp, st = chat(body, answerer, rid, max_facts=settings.max_facts, consent_ok=consent_ok,
                    region=settings.region)
    logs.event("answered", request_id=rid, provider=answerer.name, model=resp.model.model, language=body.language,
               answer_type=resp.answer_type, n_facts=st.n_facts, n_citations=len(resp.citations),
               n_masked=st.n_masked, n_passages=st.n_passages, n_passages_dropped=st.n_passages_dropped,
               input_tokens=st.input_tokens, output_tokens=st.output_tokens, reason=st.reason,
               duration_ms=round((time.perf_counter() - t0) * 1000))
    return resp


@api.post("/record-summary", response_model=RecordSummaryResponse, tags=["assistant"],
          responses={s: {"model": ErrorResponse} for s in (401, 413, 422, 500)})
def record_summary(body: RecordSummaryRequest, request: Request,
                   consent: str | None = Header(None, alias=consent_rules.HEADER, description=(
                       "The patient's consent switches that are ON. The model words the summary only with 'ai' (and "
                       "'abroad' while the provider is outside the patient's country); otherwise code writes it."))
                   ) -> RecordSummaryResponse:
    """A plain-language summary of the whole record, in sections, every sentence cited. Code chooses the facts;
    the model only words them and every sentence is checked. Without AI consent, or when the model's wording
    fails a check, the summary is written by code (summary_type 'code'). Stores nothing."""
    settings: Settings = request.app.state.settings
    answerer: Answerer = request.app.state.answerer
    try:
        given = consent_rules.parse(consent)
    except consent_rules.ConsentError as e:
        raise ServiceError("validation_error", str(e)) from None
    consent_ok = answerer.name == "mock" or not consent_rules.missing_for_ai(given, settings.ai_provider_abroad)
    rid = request.state.request_id
    t0 = time.perf_counter()
    resp, st = summarize(body, answerer, rid, consent_ok=consent_ok)
    logs.event("summarized", request_id=rid, provider=answerer.name, model=resp.model.model, language=body.language,
               summary_type=resp.summary_type, n_sections=len(resp.sections), n_facts=st.n_facts,
               n_citations=len(resp.citations), input_tokens=st.input_tokens, output_tokens=st.output_tokens,
               reason=st.reason, duration_ms=round((time.perf_counter() - t0) * 1000))
    return resp


def _embed_consent(settings: Settings, embedder: Embedder, consent: str | None) -> None:
    """The page text (or question) goes to the embedding provider: same consent rule as an AI answer."""
    try:
        given = consent_rules.parse(consent)
    except consent_rules.ConsentError as e:
        raise ServiceError("validation_error", str(e)) from None
    if embedder.name != "mock" and consent_rules.missing_for_ai(given, settings.ai_provider_abroad):
        raise ServiceError("ai_consent_required", "The patient has not agreed to AI processing"
                           + (" abroad." if settings.ai_provider_abroad else "."))


CONSENT_DOC = ("The patient's consent switches that are ON. Text goes to the embedding provider only with 'ai' "
               "(and 'abroad' while it is outside the patient's country); the mock needs none.")


@api.post("/rag/index-pages", response_model=IndexPagesResponse, tags=["page search"],
          responses={s: {"model": ErrorResponse} for s in (401, 403, 413, 422, 502)})
def index_pages(body: IndexPagesRequest, request: Request,
                consent: str | None = Header(None, alias=consent_rules.HEADER, description=CONSENT_DOC),
                ) -> IndexPagesResponse:
    """Cuts one document's page texts into chunks and embeds them. Stores nothing: the backend saves the chunks
    with the user_id on every row, searches them with WHERE user_id = :current_user (assistant/search.py), and
    sends the best ones to /chat as passages."""
    settings: Settings = request.app.state.settings
    embedder: Embedder = request.app.state.embedder
    _embed_consent(settings, embedder, consent)
    return rag.index_document(body, settings, embedder, request.state.request_id)


@api.post("/rag/embed-query", response_model=EmbedQueryResponse, tags=["page search"],
          responses={s: {"model": ErrorResponse} for s in (401, 403, 422, 502)})
def embed_query(body: EmbedQueryRequest, request: Request,
                consent: str | None = Header(None, alias=consent_rules.HEADER, description=CONSENT_DOC),
                ) -> EmbedQueryResponse:
    """The question as a vector, made by the same model as the chunks, for the backend's search."""
    settings: Settings = request.app.state.settings
    embedder: Embedder = request.app.state.embedder
    rid = request.state.request_id
    _embed_consent(settings, embedder, consent)
    return EmbedQueryResponse(request_id=rid, embedding=rag.info(embedder),
                              vector=rag.embed_question(body.question, embedder, rid))


def _error(request: Request, code: str, message: str, status: int | None = None) -> JSONResponse:
    rid = getattr(request.state, "request_id", "")
    return JSONResponse(status_code=status or STATUS[code],
                        content={"status": "error", "error_code": code, "message": message, "request_id": rid})


def create_app(settings: Settings | None = None, answerer: Answerer | None = None,
               embedder: Embedder | None = None) -> FastAPI:
    settings = settings or get_settings()
    logs.setup(settings.log_level)
    built, fell_back = build_answerer(settings)
    if fell_back:
        logs.log.warning("event=config_warning no API key for LLM_PROVIDER=%s: using the mock answerer",
                         settings.llm_provider)
    built_embedder, embed_fell_back = build_embedder(settings)
    if embed_fell_back:
        logs.log.warning("event=config_warning no API key for EMBED_PROVIDER=%s: using the mock embedder",
                         settings.embed_provider)
    if settings.internal_api_key is None:
        logs.log.warning("event=config_warning INTERNAL_API_KEY is not set: every /api/v1/ai request returns 401")

    problems = launch.key_problems(settings.internal_api_key)
    if settings.llm_provider == "mock" or fell_back:
        problems.append("LLM_PROVIDER is mock or has no API key")
    if settings.embed_provider == "mock" or embed_fell_back:
        problems.append("EMBED_PROVIDER is mock or has no API key")
    launch.check("assistant", problems)
    app = FastAPI(title="Health Assistant", version=__version__, **launch.docs_kwargs(),
                  description="Feature 2: answers a patient's questions about their own record, in Arabic or "
                              "English. Every sentence cites its document and page; safety rules are enforced by "
                              "code. No diagnosis, no judgement of results, no treatment advice.")
    app.state.settings = settings
    app.state.answerer = answerer or built
    app.state.embedder = embedder or built_embedder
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
        logging.getLogger("assistant").error("event=unhandled_exception request_id=%s type=%s",
                                              getattr(request.state, "request_id", ""), type(exc).__name__)
        return _error(request, "internal_error", "Internal error; the question was not answered.")

    @app.get("/health", response_model=HealthResponse, tags=["health"])
    def health() -> HealthResponse:
        e: Answerer = app.state.answerer
        return HealthResponse(version=__version__, region=settings.region, provider=e.name, model=e.model, provider_fallback_to_mock=fell_back,
                              embedding=rag.info(app.state.embedder), embedding_fallback_to_mock=embed_fell_back)

    app.include_router(api)
    return app


def __getattr__(name: str) -> FastAPI:
    """`uvicorn assistant.main:app` builds the app on first use, so importing this module reads no settings."""
    if name == "app":
        globals()["app"] = create_app()
        return globals()["app"]
    raise AttributeError(name)
