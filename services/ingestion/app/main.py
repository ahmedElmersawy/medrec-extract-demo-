"""FastAPI app: /health, request_id middleware, structured errors, ingestion routes."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.formparsers import MultiPartParser

from app import __version__, logs
from app.config import Settings, get_settings
from app.errors import HTTP_STATUS_CODES, STATUS, ServiceError
from app.middleware import RequestContextMiddleware
from app.router import api
from app.schemas import HealthResponse
from app.services.llm import build_provider
from app.services.llm.base import LLMProvider

MULTIPART_OVERHEAD = 256 * 1024


def _error(request: Request, code: str, message: str, status: int | None = None) -> JSONResponse:
    rid = getattr(request.state, "request_id", "")
    return JSONResponse(status_code=status or STATUS[code],
                        content={"status": "error", "error_code": code, "message": message, "request_id": rid})


def create_app(settings: Settings | None = None, provider: LLMProvider | None = None) -> FastAPI:
    settings = settings or get_settings()
    logs.setup(settings.log_level)
    built, choice = build_provider(settings)
    if settings.cache_enabled:
        logs.log.warning("event=config_warning CACHE_ENABLED=true is ignored: the service never caches to disk")
    if settings.internal_api_key is None:
        logs.log.warning("event=config_warning INTERNAL_API_KEY is not set: every /api/v1/ai request returns 401")

    max_body = settings.max_file_bytes + MULTIPART_OVERHEAD
    # Zero disk retention: keep multipart files in memory up to the body cap (default spills >1 MB to disk).
    MultiPartParser.spool_max_size = max_body + 1

    app = FastAPI(title="AI Document Ingestion Microservice", version=__version__,
                  description="Feature 0 MVP: extraction only (no diagnosis, no normal/abnormal judgement, "
                              "no summaries). Not for clinical use.")
    app.state.settings = settings
    app.state.provider = provider or built
    app.state.choice = choice
    from app.services.fetch import resolve_host

    app.state.fetch_resolver = resolve_host  # injectable for tests
    app.state.fetch_transport = None
    app.add_middleware(RequestContextMiddleware, max_body_bytes=max_body)

    @app.exception_handler(ServiceError)
    async def _service_error(request: Request, exc: ServiceError) -> JSONResponse:
        logs.event("error", request_id=getattr(request.state, "request_id", ""), error_code=exc.error_code)
        return _error(request, exc.error_code, exc.message)

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = getattr(exc, "error_code", None) or HTTP_STATUS_CODES.get(exc.status_code, "invalid_request")
        return _error(request, code, str(exc.detail), exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def _validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Field locations only: never echo submitted values (they may be URLs or document data).
        where = sorted({".".join(str(p) for p in e.get("loc", ())) for e in exc.errors()})
        return _error(request, "validation_error", f"Invalid request fields: {', '.join(where)}")

    @app.exception_handler(Exception)
    async def _unexpected(request: Request, exc: Exception) -> JSONResponse:
        logging.getLogger("ingestion").error("event=unhandled_exception request_id=%s type=%s",
                                             getattr(request.state, "request_id", ""), type(exc).__name__)
        return _error(request, "internal_error", "Internal error; the document was not processed.")

    @app.get("/health", response_model=HealthResponse, tags=["health"])
    def health() -> HealthResponse:
        return HealthResponse(version=__version__, provider=choice.name,
                              provider_fallback_to_mock=choice.fell_back_to_mock,
                              text_model=choice.text_model, vision_model=choice.vision_model)

    if settings.demo_page:
        from pathlib import Path

        from fastapi.responses import HTMLResponse

        page = (Path(__file__).parent / "static" / "demo.html").read_text(encoding="utf-8")

        @app.get("/demo", response_class=HTMLResponse, include_in_schema=False)
        def demo() -> HTMLResponse:
            # The page holds no secret: the tester types the access code, kept in this tab only.
            return HTMLResponse(page, headers={
                "Content-Security-Policy": "default-src 'none'; script-src 'self' 'unsafe-inline'; "
                                           "style-src 'unsafe-inline'; connect-src 'self'; form-action 'none'; "
                                           "frame-ancestors 'none'; base-uri 'none'",
                "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store"})

    app.include_router(api)
    return app


app = create_app()
