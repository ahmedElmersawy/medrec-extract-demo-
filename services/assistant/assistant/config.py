"""Settings from environment variables only (secrets never come from files in the repo)."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from medrec.region import DEFAULT_REGION, Region

ProviderName = Literal["mock", "anthropic", "openrouter", "gemini"]
EmbedProviderName = Literal["mock", "gemini"]

DEFAULT_MODELS = {"anthropic": "claude-haiku-5-5", "openrouter": None, "gemini": None, "mock": "mock"}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    internal_api_key: SecretStr | None = None
    # One copy of the services per legal area (medrec/region.py): chooses the emergency numbers in fixed messages.
    region: Region = DEFAULT_REGION
    llm_provider: ProviderName = "mock"
    # Consent: an AI answer needs the patient's "ai" switch, plus "abroad" while the provider is outside the
    # region's country.
    # Without them the urgent-care check still runs (code only) and every other answer is a fixed sentence.
    ai_provider_abroad: bool = True
    llm_model: str | None = None
    anthropic_api_key: SecretStr | None = None
    openrouter_api_key: SecretStr | None = None
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    gemini_api_key: SecretStr | None = None
    llm_timeout_seconds: float = 60.0
    llm_max_retries: int = 2
    llm_max_output_tokens: int = 4000
    # Page search (/rag/index-pages, /rag/embed-query). The vectors are stored by the backend, never here.
    embed_provider: EmbedProviderName = "mock"
    embed_model: str = "gemini-embedding-001"
    embed_dims: int = 768
    max_chunks: int = 400  # per document
    chunk_chars: int = 1000
    max_facts: int = 400  # facts sent to the model per question; the rest are left out with a warning
    max_body_bytes: int = 2 * 1024 * 1024
    log_level: str = "INFO"

    def model_for(self, provider: str) -> str | None:
        return self.llm_model or DEFAULT_MODELS.get(provider)

    def key_for(self, provider: str) -> str | None:
        k = {"anthropic": self.anthropic_api_key, "openrouter": self.openrouter_api_key,
             "gemini": self.gemini_api_key}.get(provider)
        return k.get_secret_value() if k and k.get_secret_value() else None


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
