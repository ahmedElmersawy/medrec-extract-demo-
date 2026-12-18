"""Settings from environment variables only (prefix BRIEF_, except the shared INTERNAL_API_KEY)."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from medrec.region import DEFAULT_REGION, Region


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore",
                                      populate_by_name=True)

    internal_api_key: SecretStr | None = None
    # One copy of the services per legal area (medrec/region.py): the legal basis and page size of the letter.
    region: Region = Field(DEFAULT_REGION, validation_alias=AliasChoices("REGION", "BRIEF_REGION"))
    max_body_bytes: int = 20 * 1024 * 1024
    log_level: str = "INFO"
    # Fonts with Latin AND Arabic letters (incl. Arabic presentation forms). Empty = look in the usual places:
    # DejaVu Sans (Linux / Docker: fonts-dejavu-core), Arial (macOS, Windows).
    font_regular: str = Field("", validation_alias=AliasChoices("BRIEF_FONT_REGULAR"))
    font_bold: str = Field("", validation_alias=AliasChoices("BRIEF_FONT_BOLD"))
    # Optional translation of the patient's OWN typed words (reason, questions...). Off by default: the text is
    # personal data, so in production use only a paid key whose terms forbid training on and keeping data.
    translate_provider: Literal["off", "mock", "gemini"] = Field(
        "off", validation_alias=AliasChoices("BRIEF_TRANSLATE_PROVIDER"))
    translate_model: str = Field("gemini-3.5-flash-lite", validation_alias=AliasChoices("BRIEF_TRANSLATE_MODEL"))
    gemini_api_key: SecretStr | None = Field(None, validation_alias=AliasChoices("BRIEF_GEMINI_API_KEY",
                                                                                "GEMINI_API_KEY"))
    # Must be set to true by whoever deploys it, confirming the Gemini key is a PAID key whose terms forbid training
    # on the text. Without it, translation stays off (the free tier may use the text: never send patient text there).
    translate_paid_key: bool = Field(False, validation_alias=AliasChoices("BRIEF_GEMINI_PAID_KEY",
                                                                         "BRIEF_TRANSLATE_PAID_KEY"))
    # Suggested questions for the doctor (D139). "code" (default): fixed sentences filled from the facts, nothing
    # sent anywhere. "gemini": the model writes them from the facts on the brief, checked by code; needs the same
    # paid-key confirmation and the patient's consent; falls back to code questions on any failure.
    questions_provider: Literal["code", "mock", "gemini"] = Field(
        "code", validation_alias=AliasChoices("BRIEF_QUESTIONS_PROVIDER"))
    questions_model: str = Field("gemini-3.5-flash-lite", validation_alias=AliasChoices("BRIEF_QUESTIONS_MODEL"))
    questions_timeout_seconds: float = Field(20.0, validation_alias=AliasChoices("BRIEF_QUESTIONS_TIMEOUT_SECONDS"))
    translate_timeout_seconds: float = Field(20.0, validation_alias=AliasChoices("BRIEF_TRANSLATE_TIMEOUT_SECONDS"))
    # PDPL consent: the translation needs the patient's "ai" switch, plus "abroad" while the provider is abroad.
    ai_provider_abroad: bool = Field(True, validation_alias=AliasChoices("BRIEF_AI_PROVIDER_ABROAD"))


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
