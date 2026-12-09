"""Service settings, from environment variables or `.env` only (hard rule 6: secrets from env)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

SERVICE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SERVICE_DIR.parent.parent

ProviderName = Literal["anthropic", "openai", "gemini", "openrouter", "mock"]

# Defaults per provider. OpenAI has none on purpose: set TEXT_MODEL / VISION_MODEL explicitly.
DEFAULT_MODELS: dict[str, tuple[str | None, str | None]] = {
    "anthropic": ("claude-haiku-5-5", "claude-sonnet-5-5"),
    "openai": (None, None),
    # OpenRouter: one key for every vendor; models by OpenRouter id, e.g. anthropic/claude-sonnet-5-5,
    # google/gemini-3.5-flash-lite, openai/<model>. Set TEXT_MODEL / VISION_MODEL explicitly.
    "openrouter": (None, None),
    # On 2026-12-03 only flash-lite answered for the AI Studio key (Flash models: 503 overloaded, 2.5: 404).
    # Set VISION_MODEL=gemini-3.8-flash in .env once Flash is available again.
    "gemini": ("gemini-3.5-flash-lite", "gemini-3.5-flash-lite"),
    "mock": ("mock", "mock"),
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(REPO_ROOT / ".env", SERVICE_DIR / ".env"),
        env_file_encoding="utf-8",
        env_ignore_empty=True,  # `ANTHROPIC_API_KEY=` in .env means "not set"
        extra="ignore",
    )

    # --- security ---
    internal_api_key: SecretStr | None = None

    # --- LLM ---
    llm_provider: ProviderName = "anthropic"
    anthropic_api_key: SecretStr | None = None
    openai_api_key: SecretStr | None = None
    gemini_api_key: SecretStr | None = None
    openrouter_api_key: SecretStr | None = None
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    text_model: str | None = None
    vision_model: str | None = None
    # Backup model (another provider is fine): used only when the main model fails or times out.
    fallback_provider: ProviderName | None = None
    fallback_text_model: str | None = None
    fallback_vision_model: str | None = None
    llm_timeout_seconds: float = 60.0
    llm_max_retries: int = 3  # SDK-level retries with backoff on 429/5xx
    llm_server_fallbacks: bool = True  # D53
    vision_batch_pages: int = 4
    llm_concurrency: int = 4  # parallel provider calls per document (batches)
    llm_max_output_tokens: int = 32000  # streamed, so long transcriptions do not hit request timeouts
    text_effort: Literal["low", "medium", "high", "xhigh", "max"] = "low"
    vision_effort: Literal["low", "medium", "high", "xhigh", "max"] = "medium"
    include_raw_text: bool = True
    response_profile: Literal["v1", "v1.1"] = "v1"  # v1 = the spec's small JSON; v1.1 = the bigger JSON
    mock_fixtures_dir: Path | None = None

    # --- limits ---
    max_file_mb: float = 20.0
    max_pages: int = 30
    demo_page: bool = False  # GET /demo: upload page for team testing (calls still need the internal key)
    max_files_per_report: int = 10  # several photos/PDFs of ONE report in one upload (pages in upload order)
    max_image_megapixels: float = 80.0
    max_image_edge: int = 1568  # long edge sent to the vision model (D40)
    render_dpi: int = 300

    # --- URL fetch (/ingest-document) ---
    allowed_url_hosts: str = "*.amazonaws.com,storage.googleapis.com"
    fetch_timeout_seconds: float = 20.0
    fetch_max_redirects: int = 3  # same host only

    # --- behaviour ---
    date_day_first: bool = False  # D41: ambiguous dd/mm vs mm/dd -> null unless true
    cache_enabled: bool = False  # hard rule 4: no on-disk cache in the service
    log_level: str = "INFO"

    @property
    def max_file_bytes(self) -> int:
        return int(self.max_file_mb * 1024 * 1024)

    @property
    def allowed_hosts(self) -> list[str]:
        return [h.strip().lower() for h in self.allowed_url_hosts.split(",") if h.strip()]

    def provider_key(self, provider: str) -> SecretStr | None:
        return {"anthropic": self.anthropic_api_key, "openai": self.openai_api_key,
                "gemini": self.gemini_api_key, "openrouter": self.openrouter_api_key}.get(provider)


@lru_cache
def get_settings() -> Settings:
    return Settings()
