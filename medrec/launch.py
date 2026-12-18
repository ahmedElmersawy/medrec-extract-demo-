"""Launch checks shared by the six AI services (decision D141). Standard library only.

APP_ENV picks how strict a service is at start-up:
- development (default): a missing key or a stand-in ("mock") provider is a warning; the API pages (/docs) are on.
- staging: the same, for the team test server.
- production: the service REFUSES TO START when anything on its list of problems is true (fail closed), and the
  API pages (/docs, /redoc, /openapi.json) are off. Problems name settings only, never their values.

Each service builds its own list (stand-in providers, missing provider keys, no Arabic font...) and calls check().
"""

from __future__ import annotations

import os

ENVS = ("development", "staging", "production")
MIN_INTERNAL_KEY = 32


class LaunchError(RuntimeError):
    pass


def app_env() -> str:
    v = os.environ.get("APP_ENV", "development").strip().lower() or "development"
    if v not in ENVS:
        raise LaunchError(f"APP_ENV must be one of {', '.join(ENVS)}.")
    return v


def is_production() -> bool:
    return app_env() == "production"


def key_problems(internal_api_key: object) -> list[str]:
    """The shared X-Internal-API-Key secret: set, and long enough to resist guessing."""
    secret = internal_api_key.get_secret_value() if hasattr(internal_api_key, "get_secret_value") else (
        internal_api_key or "")
    if not secret:
        return ["INTERNAL_API_KEY is not set"]
    if len(str(secret)) < MIN_INTERNAL_KEY:
        return [f"INTERNAL_API_KEY is shorter than {MIN_INTERNAL_KEY} characters"]
    return []


def check(service: str, problems: list[str]) -> None:
    """In production, any problem stops the service before it takes a request."""
    if problems and is_production():
        raise LaunchError(f"{service} will not start with APP_ENV=production: " + "; ".join(problems) + ".")


def docs_kwargs() -> dict:
    """FastAPI arguments: no API pages in production (the backend uses docs/api/*.json)."""
    return {"docs_url": None, "redoc_url": None, "openapi_url": None} if is_production() else {}
