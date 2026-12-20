"""FastAPI app: /health, /.well-known/jwks.json and /api/v1/connect/*.

Connects a US patient's hospital or practice records (Epic MyChart, Oracle Health, athenahealth and any other
EHR with SMART on FHIR patient access) to the app. Zero retention: tokens, codes and records pass through in
memory only; the backend stores them. Logs carry ids, counts and timings only.
"""

from __future__ import annotations

import datetime as dt
import hmac
import json
import logging
import re
import time
import uuid

from fastapi import APIRouter, Depends, FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.security import APIKeyHeader
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from connect import __version__, logs
from connect.config import Settings, get_settings
from connect.directory import VENDOR_NAMES, Directory, Provider
from connect.errors import HTTP_STATUS_CODES, STATUS, ServiceError
from connect.fetch import Reader, group
from connect.http import Http, Resolver, resolve_host
from connect.schemas import (
    AttachmentRequest,
    DisconnectRequest,
    DisconnectResponse,
    ErrorResponse,
    FetchRequest,
    FetchResponse,
    HealthResponse,
    ProviderOut,
    ProvidersResponse,
    RefreshRequest,
    StartRequest,
    StartResponse,
    TokenRequest,
    TokenResponse,
)
from connect.smart import Signer, Smart
from medrec import consent, launch

_SAFE_ID = re.compile(r"^[A-Za-z0-9._-]{8,64}$")
API_KEY_HEADER = APIKeyHeader(name="X-Internal-API-Key", auto_error=False, description="Shared internal secret")
NO_STORE = {"Cache-Control": "no-store"}
ERRORS = {s: {"model": ErrorResponse} for s in (400, 401, 403, 404, 413, 422, 502, 503)}


class _TooLarge(Exception):
    pass


class RequestContext:
    """request_id, body-size cap, one access log line per request (path only: never the query)."""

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
                               "message": "Request body is too large.", "request_id": rid}).encode()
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


def require_store_consent(x_patient_consent: str | None = Header(None, alias=consent.HEADER)) -> None:
    """Connecting copies hospital records into the app's storage: the patient's 'store' switch must be on."""
    if "store" not in consent.parse(x_patient_consent):
        raise ServiceError("consent_required", "The patient has not allowed the app to keep their records "
                                               "(X-Patient-Consent: store).")


api = APIRouter(prefix="/api/v1/connect", dependencies=[Depends(require_internal_key)])


def _provider(request: Request, pid: str) -> tuple[Provider, str]:
    s: Settings = request.app.state.settings
    p = request.app.state.directory.get(pid)
    if p is None:
        raise ServiceError("unknown_provider", "No health system has that provider_id here.")
    cid = s.client_id(p.vendor)
    if not cid:
        raise ServiceError("provider_not_configured", f"Connecting to {VENDOR_NAMES.get(p.vendor, p.vendor)} is "
                                                      "not set up here yet (no client id).")
    return p, cid


def _redirect(request: Request, uri: str) -> str:
    if uri not in request.app.state.settings.connect_redirect_uris:
        raise ServiceError("redirect_not_allowed", "redirect_uri is not one of CONNECT_REDIRECT_URIS.")
    return uri


@api.get("/providers", response_model=ProvidersResponse, tags=["connect"], responses=ERRORS,
         summary="Search the hospitals and practices a patient can connect (name, facility or city). "
                 "No patient data.")
def providers(request: Request, q: str = Query("", max_length=100), state: str | None = Query(None, max_length=2),
              vendor: str | None = Query(None, max_length=20), limit: int = Query(20, ge=1, le=50)
              ) -> ProvidersResponse:
    s: Settings = request.app.state.settings
    d: Directory = request.app.state.directory
    rows = d.search(q, state=state, vendor=vendor, limit=limit)
    logs.event("providers", request_id=request.state.request_id, n_results=len(rows))
    return ProvidersResponse(request_id=request.state.request_id, directory_built=d.built, providers=[
        ProviderOut(provider_id=p.provider_id, name=p.name, vendor=p.vendor,
                    vendor_name=VENDOR_NAMES.get(p.vendor, p.vendor), states=list(p.states), matched_place=m,
                    test_only=p.test_only, available=bool(s.client_id(p.vendor))) for p, m in rows])


@api.post("/start", response_model=StartResponse, tags=["connect"], responses=ERRORS,
          dependencies=[Depends(require_store_consent)],
          summary="Begin a connection: the sign-in address to open, plus the state and PKCE verifier the backend "
                  "keeps for 10 minutes.")
def start(body: StartRequest, request: Request) -> JSONResponse:
    p, cid = _provider(request, body.provider_id)
    out = request.app.state.smart.authorize_url(p, cid, _redirect(request, body.redirect_uri))
    logs.event("connect_started", request_id=request.state.request_id, vendor=p.vendor, provider_id=p.provider_id)
    return JSONResponse(StartResponse(request_id=request.state.request_id, provider_id=p.provider_id,
                                      **out).model_dump(), headers=NO_STORE)


def _token_out(request: Request, p: Provider, body: dict, how: str, event: str) -> JSONResponse:
    patient = body.get("patient")
    if not (isinstance(patient, str) and re.match(r"^[A-Za-z0-9\-.]{1,64}$", patient)):
        if event == "connected":
            raise ServiceError("provider_error", "The health system did not say which patient record was shared.")
        patient = None  # some servers leave it out on refresh: the backend keeps the one from /token
    logs.event(event, request_id=request.state.request_id, vendor=p.vendor, provider_id=p.provider_id,
               has_refresh_token=bool(body.get("refresh_token")), client_auth=how)
    out = TokenResponse(request_id=request.state.request_id, provider_id=p.provider_id,
                        access_token=str(body["access_token"]),
                        expires_in=body.get("expires_in") if isinstance(body.get("expires_in"), int) else None,
                        refresh_token=body.get("refresh_token") or None, scope=body.get("scope"), patient=patient,
                        client_auth=how)  # type: ignore[arg-type]
    return JSONResponse(out.model_dump(), headers=NO_STORE)


@api.post("/token", response_model=TokenResponse, tags=["connect"], responses=ERRORS,
          dependencies=[Depends(require_store_consent)],
          summary="Finish the connection: trade the one-time code from the return address for tokens and the "
                  "patient's id on that server. Check `state` BEFORE calling.")
def token(body: TokenRequest, request: Request) -> JSONResponse:
    p, cid = _provider(request, body.provider_id)
    out, how = request.app.state.smart.exchange(p, cid, body.code, body.code_verifier,
                                                _redirect(request, body.redirect_uri))
    return _token_out(request, p, out, how, "connected")


@api.post("/refresh", response_model=TokenResponse, tags=["connect"], responses=ERRORS,
          dependencies=[Depends(require_store_consent)],
          summary="A new access token from the refresh token, without a new sign-in. Store the new refresh "
                  "token if one comes back (some servers rotate it).")
def refresh(body: RefreshRequest, request: Request) -> JSONResponse:
    p, cid = _provider(request, body.provider_id)
    out, how = request.app.state.smart.refresh(p, cid, body.refresh_token)
    if not out.get("refresh_token"):
        out["refresh_token"] = body.refresh_token  # not rotated: the old one stays valid
    return _token_out(request, p, out, how, "refreshed")


@api.post("/fetch", response_model=FetchResponse, tags=["connect"], responses=ERRORS,
          dependencies=[Depends(require_store_consent)],
          summary="Read the patient's records from the connected server, split into dated FHIR documents for "
                  "ingestion, plus the files (notes, report PDFs) to download with /attachment.")
def fetch(body: FetchRequest, request: Request) -> FetchResponse:
    p, _ = _provider(request, body.provider_id)
    rid = request.state.request_id
    t0 = time.perf_counter()
    resources, skipped, pages = request.app.state.reader.read(p, body.access_token, body.patient,
                                                              body.since.isoformat() if body.since else None)
    docs, attachments = group(p, resources)
    today = dt.date.today()
    logs.event("fetched", request_id=rid, vendor=p.vendor, provider_id=p.provider_id, n_resources=len(resources),
               n_documents=len(docs), n_attachments=len(attachments), n_pages=pages, n_skipped=len(skipped),
               duration_ms=round((time.perf_counter() - t0) * 1000))
    return FetchResponse(request_id=rid, provider_id=p.provider_id,
                         fetched_at=dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
                         next_since=(today - dt.timedelta(days=30)).isoformat(), documents=docs,
                         attachments=attachments, skipped=skipped, n_resources=len(resources))  # type: ignore[arg-type]


@api.post("/attachment", tags=["connect"], response_class=Response,
          responses={200: {"content": {"application/octet-stream": {}},
                           "description": "The file's bytes; its type is in Content-Type."}, **ERRORS},
          dependencies=[Depends(require_store_consent)],
          summary="Download one file listed by /fetch (a note or report PDF) from the connected server.")
def attachment(body: AttachmentRequest, request: Request) -> Response:
    s: Settings = request.app.state.settings
    p, _ = _provider(request, body.provider_id)
    data, ctype = request.app.state.reader.attachment(p, body.access_token, body.url, body.content_type,
                                                      s.connect_max_attachment_bytes)
    logs.event("attachment", request_id=request.state.request_id, vendor=p.vendor, provider_id=p.provider_id,
               bytes=len(data))
    return Response(data, media_type=ctype, headers=NO_STORE)


@api.post("/disconnect", response_model=DisconnectResponse, tags=["connect"], responses=ERRORS,
          summary="End the access at the server where it offers that (token revocation). Delete the stored "
                  "tokens either way. No consent needed: this is the patient withdrawing.")
def disconnect(body: DisconnectRequest, request: Request) -> DisconnectResponse:
    p, cid = _provider(request, body.provider_id)
    try:
        ok = request.app.state.smart.revoke(p, cid, body.token)
    except ServiceError:
        ok = False  # the backend deletes the tokens anyway; never block a patient's disconnect
    logs.event("disconnected", request_id=request.state.request_id, vendor=p.vendor, provider_id=p.provider_id)
    return DisconnectResponse(request_id=request.state.request_id, revoked=ok)


def _error(request: Request, code: str, message: str, status: int | None = None) -> JSONResponse:
    rid = getattr(request.state, "request_id", "")
    return JSONResponse(status_code=status or STATUS[code], headers=NO_STORE,
                        content={"status": "error", "error_code": code, "message": message, "request_id": rid})


def _problems(settings: Settings, directory_error: str | None, signer_error: str | None) -> list[str]:
    out = launch.key_problems(settings.internal_api_key)
    if not settings.connect_redirect_uris:
        out.append("CONNECT_REDIRECT_URIS is not set")
    if any(u.lower().startswith("http://") for u in settings.connect_redirect_uris):
        out.append("CONNECT_REDIRECT_URIS has an http:// address")
    if not settings.connect_directory_path:
        out.append("CONNECT_DIRECTORY_PATH is not set")
    if directory_error:
        out.append(directory_error)
    if settings.connect_private_key_pem is None:
        out.append("CONNECT_PRIVATE_KEY_PEM is not set (needed for refresh tokens)")
    if signer_error:
        out.append(signer_error)
    if not any(settings.client_id(v) for v in VENDOR_NAMES if v != "smart_sandbox"):
        out.append("no CONNECT_<VENDOR>_CLIENT_ID is set")
    return out


def create_app(settings: Settings | None = None, resolver: Resolver = resolve_host) -> FastAPI:
    settings = settings or get_settings()
    logs.setup(settings.log_level)
    if settings.internal_api_key is None:
        logs.log.warning("event=config_warning INTERNAL_API_KEY is not set: every /api/v1 request returns 401")
    prod = launch.is_production()
    directory_error = signer_error = None
    try:
        directory = Directory.load(settings.connect_directory_path, include_test=not prod)
    except (OSError, ValueError, KeyError, TypeError):
        directory_error = "CONNECT_DIRECTORY_PATH could not be read"
        directory = Directory.load(None, include_test=not prod)
    signer = None
    if settings.connect_private_key_pem is not None:
        try:
            signer = Signer(settings.connect_private_key_pem.get_secret_value(), settings.connect_key_id)
        except ValueError as e:
            signer_error = str(e)
    problems = _problems(settings, directory_error, signer_error)
    for p in problems:
        logs.log.warning("event=config_warning %s", p)
    launch.check("connect", problems)
    app = FastAPI(title="US Record Connection", version=__version__, **launch.docs_kwargs(),
                  description="Connects a patient's hospital and practice records through SMART on FHIR patient "
                              "access (Epic MyChart, Oracle Health, athenahealth and others). Code only, no AI "
                              "model. Stores nothing: the backend keeps the tokens.")
    http = Http(settings.connect_timeout_seconds, resolver)
    app.state.settings = settings
    app.state.directory = directory
    app.state.smart = Smart(http, signer)
    app.state.reader = Reader(http, settings.connect_max_pages, settings.connect_max_resources)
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
        # Field locations only: never echo submitted values (they are tokens and codes).
        where = sorted({".".join(str(p) for p in e.get("loc", ())) for e in exc.errors()})
        return _error(request, "validation_error", f"Invalid request fields: {', '.join(where)[:500]}")

    @app.exception_handler(Exception)
    async def _unexpected(request: Request, exc: Exception) -> JSONResponse:
        logging.getLogger("connect").error("event=unhandled_exception request_id=%s type=%s",
                                           getattr(request.state, "request_id", ""), type(exc).__name__)
        return _error(request, "internal_error", "Internal error; nothing was changed.")

    @app.get("/health", response_model=HealthResponse, tags=["health"])
    def health() -> HealthResponse:
        return HealthResponse(version=__version__)

    @app.get("/.well-known/jwks.json", tags=["health"],
             summary="The public half of the signing key. The backend serves this at the public JWKS address "
                     "registered with each vendor. Public by design: no secret in it.")
    def jwks() -> JSONResponse:
        if signer is None:
            raise ServiceError("not_found", "No signing key is set.")
        return JSONResponse(signer.jwks(), headers={"Cache-Control": "max-age=3600"})

    app.include_router(api)
    return app


def __getattr__(name: str) -> FastAPI:
    """`uvicorn connect.main:app` builds the app on first use, so importing this module reads no settings."""
    if name == "app":
        globals()["app"] = create_app()
        return globals()["app"]
    raise AttributeError(name)
