"""Settings from environment variables only. Client ids are per EHR vendor; one signing key serves them all."""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

VENDORS = ("epic", "oracle", "athena", "meditech", "nextgen", "eclinicalworks", "veradigm", "smart_sandbox")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    internal_api_key: SecretStr | None = None
    # The app's sign-in return addresses, exactly as registered with every vendor (comma separated). /start
    # refuses any other address, so a stolen code cannot be sent elsewhere.
    connect_redirect_uris: Annotated[list[str], NoDecode] = []
    # The compact hospital list made by tools/build_connect_directory.py (json or json.gz). Without it only
    # the vendor-wide entries (athenahealth) and, outside production, the test servers are offered.
    connect_directory_path: str | None = None
    # One RSA key signs the app's sign-in assertion (private_key_jwt, RS384) for every vendor. Its public half
    # is served at /.well-known/jwks.json and registered with each vendor. A confidential client is what gets
    # refresh tokens, so records keep updating without a new sign-in.
    connect_private_key_pem: SecretStr | None = None
    connect_key_id: str | None = None  # default: the key's RFC 7638 thumbprint
    # Client ids from each vendor's developer registration (public values, still set per environment).
    connect_epic_client_id: str | None = None
    connect_oracle_client_id: str | None = None
    connect_athena_client_id: str | None = None
    connect_meditech_client_id: str | None = None
    connect_nextgen_client_id: str | None = None
    connect_eclinicalworks_client_id: str | None = None
    connect_veradigm_client_id: str | None = None
    connect_smart_sandbox_client_id: str | None = "medrec-connect-test"  # the public SMART test server
    connect_timeout_seconds: float = 30.0
    connect_max_pages: int = 60  # pages followed per resource search
    connect_max_resources: int = 20000  # resources read in one /fetch
    connect_max_attachment_bytes: int = 20 * 1024 * 1024
    max_body_bytes: int = 1024 * 1024
    log_level: str = "INFO"

    @field_validator("connect_redirect_uris", mode="before")
    @classmethod
    def _split(cls, v: object) -> list[str]:
        if isinstance(v, str):
            return [x.strip() for x in v.split(",") if x.strip()]
        return list(v or [])  # type: ignore[call-overload]

    def client_id(self, vendor: str) -> str | None:
        return getattr(self, f"connect_{vendor}_client_id", None) or None


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
