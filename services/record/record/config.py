"""Settings from environment variables only."""

from __future__ import annotations

from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    internal_api_key: SecretStr | None = None
    max_documents: int = 500  # documents in one record request
    max_items: int = 50000  # labs + medications + vitals across all documents
    max_body_bytes: int = 20 * 1024 * 1024
    log_level: str = "INFO"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
