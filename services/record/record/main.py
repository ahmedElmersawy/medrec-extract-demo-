"""FastAPI app: /health and POST /api/v1/ai/build-record.

Zero retention: nothing is written to disk or cached; the documents and the record live only in memory for the
duration of the call. Logs carry ids, counts and timings only.
"""

from __future__ import annotations

import hmac
import json
import logging
import re
import time
import uuid

from fastapi import APIRouter, Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.security import APIKeyHeader
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from medrec import launch
from record import __version__, logs
from record.build import build_record
from record.config import Settings, get_settings
from record.errors import HTTP_STATUS_CODES, STATUS, ServiceError
from record.ips import build_summary, dumps
from record.schemas import (
    BuildRecordRequest,
    ErrorResponse,
    HealthResponse,
    PatientSummaryRequest,
    RecordResponse,
)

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


api = APIRouter(prefix="/api/v1/ai", dependencies=[Depends(require_internal_key)])


@api.post("/build-record", response_model=RecordResponse, tags=["record"],
          responses={s: {"model": ErrorResponse} for s in (400, 401, 413, 422, 500)},
          summary="Merge a patient's Layer 0 JSON documents into one record: timeline, tests over time, "
                  "medicines with dose history, vitals, allergies, conditions. Code only, no model.")
def build(body: BuildRecordRequest, request: Request) -> RecordResponse:
    s: Settings = request.app.state.settings
    rid = request.state.request_id
    t0 = time.perf_counter()
    rec = build_record(body, request_id=rid, max_documents=s.max_documents, max_items=s.max_items)
    logs.event("record_built", request_id=rid, n_documents=len(rec.documents), n_tests=len(rec.tests),
               n_medications=len(rec.medications), n_vitals=len(rec.vitals), n_allergies=len(rec.allergies),
               n_conditions=len(rec.conditions), n_review=len(rec.review_reasons),
               duration_ms=round((time.perf_counter() - t0) * 1000))
    return rec


@api.post("/patient-summary", tags=["record"], response_class=Response,
          responses={200: {"content": {"application/fhir+json": {}},
                           "description": "A FHIR R4 document Bundle shaped as an International Patient Summary."},
                     **{s: {"model": ErrorResponse} for s in (400, 401, 413, 422, 500)}},
          summary="Export the patient's record as one FHIR document (International Patient Summary): allergies, "
                  "problems, medicines, results, vitals. Code only, no model.")
def patient_summary(body: PatientSummaryRequest, request: Request) -> Response:
    s: Settings = request.app.state.settings
    rid = request.state.request_id
    t0 = time.perf_counter()
    rec = build_record(BuildRecordRequest(documents=body.documents), request_id=rid, max_documents=s.max_documents,
                       max_items=s.max_items)
    bundle, skipped = build_summary(rec, body.patient)
    logs.event("summary_built", request_id=rid, n_documents=len(rec.documents), n_entries=len(bundle["entry"]),
               n_skipped=sum(skipped.values()), duration_ms=round((time.perf_counter() - t0) * 1000))
    return Response(dumps(bundle), media_type="application/fhir+json",
                    headers={"Cache-Control": "no-store", "X-Summary-Skipped": ",".join(
                        f"{k}={v}" for k, v in skipped.items() if v) or "none"})


def _error(request: Request, code: str, message: str, status: int | None = None) -> JSONResponse:
    rid = getattr(request.state, "request_id", "")
    return JSONResponse(status_code=status or STATUS[code],
                        content={"status": "error", "error_code": code, "message": message, "request_id": rid})


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    logs.setup(settings.log_level)
    if settings.internal_api_key is None:
        logs.log.warning("event=config_warning INTERNAL_API_KEY is not set: every /api/v1/ai request returns 401")
    launch.check("record", launch.key_problems(settings.internal_api_key))
    app = FastAPI(title="Patient Record & Timeline", version=__version__, **launch.docs_kwargs(),
                  description="Layer 1: merges a patient's Layer 0 documents into one record (timeline, tests over "
                              "time, medicines, vitals). Code only: no AI model, no normal/abnormal judgement, "
                              "values never converted. Stores nothing.")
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
        # Field locations only: never echo submitted values (they are medical data).
        where = sorted({".".join(str(p) for p in e.get("loc", ())) for e in exc.errors()})
        return _error(request, "validation_error", f"Invalid request fields: {', '.join(where)[:500]}")

    @app.exception_handler(Exception)
    async def _unexpected(request: Request, exc: Exception) -> JSONResponse:
        logging.getLogger("record").error("event=unhandled_exception request_id=%s type=%s",
                                          getattr(request.state, "request_id", ""), type(exc).__name__)
        return _error(request, "internal_error", "Internal error; the record was not built.")

    @app.get("/health", response_model=HealthResponse, tags=["health"])
    def health() -> HealthResponse:
        return HealthResponse(version=__version__)

    app.include_router(api)
    return app


def __getattr__(name: str) -> FastAPI:
    """`uvicorn record.main:app` builds the app on first use, so importing this module reads no settings."""
    if name == "app":
        globals()["app"] = create_app()
        return globals()["app"]
    raise AttributeError(name)
