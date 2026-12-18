"""FastAPI app: /health and POST /api/v1/ai/visit-brief.

Zero retention: the record, the patient's text and the PDF live only in memory for the duration of the call.
Logs carry ids, counts and timings only.
"""

from __future__ import annotations

import base64
import hmac
import json
import logging
import re
import time
import uuid
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.security import APIKeyHeader
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from brief import __version__, logs
from brief.build import build_brief
from brief.config import Settings, get_settings
from brief.errors import HTTP_STATUS_CODES, STATUS, ServiceError
from brief.letter import LetterRequest, LetterResponse
from brief.letter import render as render_letter
from brief.pdf import render
from brief.schemas import (
    BriefContent,
    BriefSections,
    ErrorResponse,
    HealthResponse,
    Suggestion,
    VisitBriefRequest,
    VisitBriefResponse,
    WindowOut,
)
from brief.suggest import gemini_writer, mock_writer, suggest
from brief.translate import translator
from medrec import consent as consent_rules
from medrec import launch

_SAFE_ID = re.compile(r"^[A-Za-z0-9._-]{8,64}$")
API_KEY_HEADER = APIKeyHeader(name="X-Internal-API-Key", auto_error=False, description="Shared internal secret")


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


def _writer(settings: Settings, consent: frozenset[str], period: str):
    """The model that writes suggested questions, or None (code questions). Fail closed: no paid key or no consent,
    no model."""
    if settings.questions_provider == "mock":
        return mock_writer
    if settings.questions_provider != "gemini" or not settings.translate_paid_key:
        return None
    if consent_rules.missing_for_ai(consent, settings.ai_provider_abroad):
        return None
    return gemini_writer(settings, period)


def _vu(value: str | None, unit: str | None) -> str:
    return f"{value} {unit}".strip() if value and unit else (value or "–")


def sections(c: BriefContent) -> BriefSections:
    """Short lines for the app's preview, written by code from the content (English labels, values as printed)."""
    p1 = c.page1
    ac = [f"Allergies (patient): {c.allergies.original}" if c.allergies else "Allergies (patient): not given",
          f"Conditions (patient): {c.conditions.original}" if c.conditions else "Conditions (patient): not given"]
    ac += [f"{r.kind.capitalize()} in documents: {r.name}" for r in p1.recorded]
    meds = [" ".join(x for x in (m.name, m.dosage, m.frequency) if x) for m in p1.confirmed_medications]
    meds += [f"{x} (added by the patient)" for x in p1.other_medications]
    meds += [" ".join(x for x in (m.name, m.dosage, m.frequency) if x) + " (in documents, not confirmed)"
             for m in p1.unconfirmed_medications]
    labs = []
    for r in p1.tests:
        line = f"{r.name}: {_vu(r.value, r.unit)} ({r.date or 'no date'}"
        if r.previous_value:
            line += f"; previous {_vu(r.previous_value, r.unit)} on {r.previous_date or 'no date'}"
        line += ")"
        if r.flag:
            line += f' flag "{r.flag}"'
        labs.append(line)
    qs = [" / ".join(x for x in (q.en, q.ar) if x) for q in c.suggestions]
    return BriefSections(allergies_and_conditions=ac, active_medications=meds, recent_key_labs=labs,
                         suggested_questions_for_doctor=qs)


def make_brief(body: VisitBriefRequest, settings: Settings, request_id: str,
               consent: frozenset[str] = frozenset(), today: date | None = None) -> VisitBriefResponse:
    """Content + PDF. Also used by the team test page. Without the patient's consent to AI processing (and to
    transfer abroad), the brief is still made, without translating the patient's text and with code questions."""
    t0 = time.perf_counter()
    today = today or date.today()
    as_of = body.options.as_of or today
    allowed = settings.translate_provider != "gemini" or not consent_rules.missing_for_ai(
        consent, settings.ai_provider_abroad)  # off / mock send nothing anywhere
    tr = translator(settings, body.options.translate and allowed,
                    known=[body.patient.name] if body.patient.name else [])
    content = build_brief(body, as_of=as_of, translate=tr, today=today)
    approved = body.patient.approved_suggestions
    source = "none"
    if approved is not None:  # final: the patient's choice, no model call
        content.suggestions = [Suggestion(en=(a.en or "").strip() or None, ar=(a.ar or "").strip() or None,
                                          source="patient") for a in approved if (a.en or "").strip()
                               or (a.ar or "").strip()]
        content.suggestions_approved = True
        source = "patient"
    elif body.options.suggest_questions:
        period = f"{content.period_from} to {content.as_of}"
        w = _writer(settings, consent, period)
        content.suggestions = suggest(content, w)
        source = "model" if w is not None else "code"
    stage = "preview" if content.suggestions and not content.suggestions_approved else "final"
    pdf, pages, content = render(content, settings.font_regular, settings.font_bold)
    p1 = content.page1
    logs.event("brief_built", request_id=request_id, n_documents=len(content.appendix.documents),
               n_results=len(p1.tests), n_medicines=len(p1.confirmed_medications) + len(p1.unconfirmed_medications),
               n_vitals=len(p1.vitals), n_visits=len(content.appendix.visits), n_checks=len(content.appendix.checks),
               n_pages=pages, language=content.language,
               translated=sum(1 for x in content.patient_text if x.translation),
               window_days=(date.fromisoformat(content.as_of) - date.fromisoformat(content.period_from)).days,
               n_suggested=len(content.suggestions), n_suggested_ai=sum(q.source == "ai" for q in content.suggestions),
               suggest_source=source, stage=stage, duration_ms=round((time.perf_counter() - t0) * 1000))
    window = WindowOut(start_date=content.period_from, end_date=content.as_of, label=content.period_label_en,
                       label_ar=content.period_label_ar)
    return VisitBriefResponse(request_id=request_id, stage=stage, time_window=window, language=content.language,
                              brief_sections=sections(content), suggested_questions=content.suggestions,
                              content=content, pdf_base64=base64.b64encode(pdf).decode(), pages=pages,
                              page_count=pages)


api = APIRouter(prefix="/api/v1/ai", dependencies=[Depends(require_internal_key)])


@api.post("/visit-brief", response_model=VisitBriefResponse, tags=["brief"],
          responses={200: {"content": {"application/pdf": {}}},
                     **{s: {"model": ErrorResponse} for s in (400, 401, 413, 422, 500)}},
          summary="Make the doctor visit brief (PDF + content) from the patient's Layer 1 record and what the "
                  "patient typed. Code only; the optional translation of the patient's text is the only model step.")
def visit_brief(body: VisitBriefRequest, request: Request,
                format: Literal["json", "pdf"] = Query("json", description="pdf: return the PDF file only."),
                consent: str | None = Header(None, alias=consent_rules.HEADER, description=(
                    "The patient's consent switches that are ON, e.g. 'store,ai,abroad'. The patient's text is "
                    "translated only with 'ai' (and 'abroad' while the provider is outside Saudi Arabia)."))):
    try:
        given = consent_rules.parse(consent)
    except consent_rules.ConsentError as e:
        raise ServiceError("validation_error", str(e)) from None
    out = make_brief(body, request.app.state.settings, request.state.request_id, given)
    if format == "pdf":
        return Response(base64.b64decode(out.pdf_base64), media_type="application/pdf",
                        headers={"Content-Disposition": 'inline; filename="visit-brief.pdf"',
                                 "Cache-Control": "no-store"})
    return out


@api.post("/records-request-letter", response_model=LetterResponse, tags=["letter"],
          responses={200: {"content": {"application/pdf": {}}},
                     **{s: {"model": ErrorResponse} for s in (400, 401, 413, 422, 500)}},
          summary="A letter the patient sends a hospital or clinic to ask for a copy of their records (Arabic, "
                  "English or both). Code only, no model. The wording is a draft until the lawyer approves it.")
def records_request_letter(body: LetterRequest, request: Request,
                           format: Literal["json", "pdf"] = Query("json", description="pdf: the PDF file only.")):
    s: Settings = request.app.state.settings
    t0 = time.perf_counter()
    pdf, pages, texts = render_letter(body, body.as_of or date.today(), s.font_regular, s.font_bold, s.region)
    logs.event("letter_built", request_id=request.state.request_id, language=body.language, n_pages=pages,
               duration_ms=round((time.perf_counter() - t0) * 1000))
    if format == "pdf":
        return Response(pdf, media_type="application/pdf", headers={
            "Content-Disposition": 'inline; filename="records-request.pdf"', "Cache-Control": "no-store"})
    return LetterResponse(request_id=request.state.request_id, text_en=texts.get("en"), text_ar=texts.get("ar"),
                          pdf_base64=base64.b64encode(pdf).decode(), pages=pages)


def _error(request: Request, code: str, message: str, status: int | None = None) -> JSONResponse:
    rid = getattr(request.state, "request_id", "")
    return JSONResponse(status_code=status or STATUS[code],
                        content={"status": "error", "error_code": code, "message": message, "request_id": rid})


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    logs.setup(settings.log_level)
    if settings.internal_api_key is None:
        logs.log.warning("event=config_warning INTERNAL_API_KEY is not set: every /api/v1/ai request returns 401")
    if settings.translate_provider == "gemini" and not settings.translate_paid_key:
        logs.log.warning("event=config_warning translation is OFF: set BRIEF_TRANSLATE_PAID_KEY=true only for a paid "
                         "Gemini key whose terms forbid training on the text")
    elif settings.translate_provider == "gemini":
        logs.log.warning("event=config_warning translation sends the patient's typed text to Gemini: use only a "
                         "paid key whose terms forbid training on it")
    problems = launch.key_problems(settings.internal_api_key)
    for name, value in (("BRIEF_TRANSLATE_PROVIDER", settings.translate_provider),
                        ("BRIEF_QUESTIONS_PROVIDER", settings.questions_provider)):
        if value == "mock":
            problems.append(f"{name} is mock")
        if value == "gemini" and not settings.translate_paid_key:
            problems.append(f"{name}=gemini without BRIEF_GEMINI_PAID_KEY=true")
        if value == "gemini" and settings.gemini_api_key is None:
            problems.append(f"{name}=gemini without BRIEF_GEMINI_API_KEY")
    try:
        from brief.pdf import register_fonts
        register_fonts(settings.font_regular, settings.font_bold)
    except ServiceError:
        problems.append("no font with Arabic letters (install fonts-dejavu-core or set BRIEF_FONT_REGULAR)")
    launch.check("brief", problems)
    app = FastAPI(title="Doctor Visit Brief", version=__version__, **launch.docs_kwargs(),
                  description="Layer 2: a one-page brief for the doctor, built from the patient's Layer 1 record and "
                              "what the patient typed. Code only: no interpretation, values as printed, every fact "
                              "with its source document. Stores nothing.")
    app.state.settings = settings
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
        logging.getLogger("brief").error("event=unhandled_exception request_id=%s type=%s",
                                         getattr(request.state, "request_id", ""), type(exc).__name__)
        return _error(request, "internal_error", "Internal error; the brief was not made.")

    @app.get("/health", response_model=HealthResponse, tags=["health"])
    def health() -> HealthResponse:
        return HealthResponse(version=__version__)

    app.include_router(api)
    return app


def __getattr__(name: str) -> FastAPI:
    """`uvicorn brief.main:app` builds the app on first use, so importing this module reads no settings."""
    if name == "app":
        globals()["app"] = create_app()
        return globals()["app"]
    raise AttributeError(name)
