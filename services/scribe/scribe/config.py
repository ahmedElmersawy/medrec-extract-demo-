"""Settings from environment variables only (prefix SCRIBE_; API keys also read without the prefix)."""

from __future__ import annotations

from functools import lru_cache
from typing import Any, Literal

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


def _key(name: str) -> Any:
    return Field(default=None, validation_alias=AliasChoices(f"SCRIBE_{name}", name))


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore",
                                      env_prefix="SCRIBE_", populate_by_name=True)

    internal_api_key: SecretStr | None = _key("INTERNAL_API_KEY")

    # S1: which pipeline answers
    approach: Literal["A", "B"] = "B"
    allow_approach_override: bool = False  # test page / benchmark may pick A or B per request

    # S2: speech-to-text (approach B)
    stt_provider: Literal["mock", "openai", "elevenlabs", "openai_compatible"] = "mock"
    stt_model: str = ""  # openai: gpt-4o-transcribe-diarize; elevenlabs: scribe_v2; groq: whisper-large-v3-turbo
    stt_base_url: str = ""  # openai_compatible only, e.g. https://api.groq.com/openai/v1
    elevenlabs_zero_retention: bool = True  # enable_logging=false (needs an ElevenLabs plan that allows it)

    # S3: text model (approach B) and audio model (approach A)
    llm_provider: Literal["mock", "openai_compatible", "anthropic"] = "mock"
    llm_model: str = ""
    llm_base_url: str = "https://api.openai.com/v1"  # OpenRouter, DeepSeek, Gemini's OpenAI endpoint...
    audio_provider: Literal["mock", "gemini"] = "mock"
    audio_model: str = ""
    # PDPL consent: with any real provider set, the request needs X-Patient-Consent with "ai", plus "abroad"
    # unless every provider used runs in Saudi Arabia (e.g. a local Whisper server): then set this to false.
    ai_provider_abroad: bool = True

    openai_api_key: SecretStr | None = _key("OPENAI_API_KEY")
    elevenlabs_api_key: SecretStr | None = _key("ELEVENLABS_API_KEY")
    stt_api_key: SecretStr | None = None  # openai_compatible STT (e.g. a Groq key)
    llm_api_key: SecretStr | None = None  # openai_compatible text model (falls back to OPENAI_API_KEY)
    anthropic_api_key: SecretStr | None = _key("ANTHROPIC_API_KEY")
    gemini_api_key: SecretStr | None = _key("GEMINI_API_KEY")

    max_output_tokens: int = 16000
    provider_timeout_seconds: float = 180.0
    provider_max_retries: int = 2

    # S8: input limits
    max_audio_mb: float = 100.0
    max_audio_minutes: float = 90.0

    # audio_url endpoint (same SSRF rules as Layer 0)
    allowed_url_hosts: list[str] = Field(default_factory=list)
    fetch_timeout_seconds: float = 60.0
    fetch_max_redirects: int = 2

    log_level: str = "INFO"

    @property
    def max_audio_bytes(self) -> int:
        return int(self.max_audio_mb * 1024 * 1024)

    @property
    def max_body_bytes(self) -> int:
        return self.max_audio_bytes + 1024 * 1024


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
