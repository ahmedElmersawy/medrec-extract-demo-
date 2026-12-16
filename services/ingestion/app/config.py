"""Service settings, from environment variables or `.env` only (hard rule 6: secrets from env)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr, model_validator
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
    # PDPL: names, file / ID numbers, phones, e-mails and dates of birth in the PAGE TEXT are replaced by
    # placeholders before the provider sees it (medrec.deid). Page images are not covered.
    deid_text: bool = True
    # PDPL consent (medrec.consent): before a document goes to the model, the request must carry
    # X-Patient-Consent with "ai" (and "abroad" while the provider is outside Saudi Arabia). Fail closed.
    consent_required: bool = True
    ai_provider_abroad: bool = True  # true for every provider used today (Anthropic, Gemini, OpenAI)
    # WhatsApp has no app screen to ask on: the consent the patient gave when they linked WhatsApp, as the
    # header value (e.g. "store,ai,abroad"). Empty: documents that need the model get a consent error.
    whatsapp_consent: str = ""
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
    max_fhir_resources: int = 10000  # resources in one FHIR upload (Bundle entries, nested Bundles included)
    max_health_export_mb: float = 100.0  # Apple Health export.zip (bigger than reports; read as a stream, in memory)
    vitals_per_type: int = 10  # Apple Health: keep the latest N readings of each vital (heart rate, weight...)
    max_image_edge: int = 1568  # long edge sent to the vision model (D40)
    render_dpi: int = 300

    # --- URL fetch (/ingest-document) ---
    allowed_url_hosts: str = "*.amazonaws.com,storage.googleapis.com"
    fetch_timeout_seconds: float = 20.0
    fetch_max_redirects: int = 3  # same host only

    # --- health links / health cards (/ingest-health-link) ---
    health_card_verify: bool = True  # fetch the issuer's public keys and check each card's signature
    health_link_recipient: str = "Medical Records app"  # the name a SMART Health Link server is told

    # --- email intake (/ingest-email) ---
    email_min_inline_image_kb: int = 50  # smaller inline pictures (logos, signatures) are not read

    # --- WhatsApp Business bot (OFF by default: Meta's policy on health data needs legal review first) ---
    whatsapp_enabled: bool = False
    whatsapp_verify_token: SecretStr | None = None  # the token typed in Meta's webhook setup
    whatsapp_app_secret: SecretStr | None = None  # signs every webhook call (X-Hub-Signature-256)
    whatsapp_access_token: SecretStr | None = None  # downloads the media files
    whatsapp_graph_url: str = "https://graph.facebook.com/v21.0"
    whatsapp_result_url: str | None = None  # the backend URL that receives each result (with the internal key)
    whatsapp_reply: bool = False  # send "received" back to the sender (never any health content)

    # --- behaviour ---
    date_day_first: bool = False  # D41: ambiguous dd/mm vs mm/dd -> null unless true
    date_month_first: bool = False  # D134: true in the US copy (03/04/2026 = 4 March); never both
    cache_enabled: bool = False  # hard rule 4: no on-disk cache in the service
    log_level: str = "INFO"

    @model_validator(mode="after")
    def _one_date_order(self) -> Settings:
        if self.date_day_first and self.date_month_first:
            raise ValueError("DATE_DAY_FIRST and DATE_MONTH_FIRST cannot both be true")
        return self

    @property
    def max_file_bytes(self) -> int:
        return int(self.max_file_mb * 1024 * 1024)

    @property
    def max_health_export_bytes(self) -> int:
        return int(self.max_health_export_mb * 1024 * 1024)

    @property
    def allowed_hosts(self) -> list[str]:
        return [h.strip().lower() for h in self.allowed_url_hosts.split(",") if h.strip()]

    def provider_key(self, provider: str) -> SecretStr | None:
        return {"anthropic": self.anthropic_api_key, "openai": self.openai_api_key,
                "gemini": self.gemini_api_key, "openrouter": self.openrouter_api_key}.get(provider)


@lru_cache
def get_settings() -> Settings:
    return Settings()
