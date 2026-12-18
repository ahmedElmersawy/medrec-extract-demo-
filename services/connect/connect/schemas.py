"""Request and response shapes. Tokens, codes and patient ids are passed through, never stored or logged."""

from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ProviderId = Field(pattern=r"^[a-z_]+-[a-z0-9]{3,32}$", max_length=48)
Token = Field(min_length=8, max_length=16384)
PatientId = Field(pattern=r"^[A-Za-z0-9\-.]{1,64}$")


class _In(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ErrorResponse(BaseModel):
    status: Literal["error"] = "error"
    error_code: str
    message: str
    request_id: str


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    service: str = "connect"
    version: str


class ProviderOut(BaseModel):
    provider_id: str
    name: str
    vendor: str
    vendor_name: str
    states: list[str]
    matched_place: str | None = Field(None, description="The facility the search words matched, when not the name.")
    test_only: bool = Field(description="A test server with made-up patients (development and staging only).")
    available: bool = Field(description="False when this vendor's client id is not set here yet: show it greyed "
                                        "out or hide it.")


class ProvidersResponse(BaseModel):
    status: Literal["success"] = "success"
    request_id: str
    directory_built: str | None
    providers: list[ProviderOut]


class StartRequest(_In):
    provider_id: str = ProviderId
    redirect_uri: str = Field(max_length=512, description="One of CONNECT_REDIRECT_URIS, as registered with the "
                                                          "vendor.")


class StartResponse(BaseModel):
    status: Literal["success"] = "success"
    request_id: str
    provider_id: str
    authorize_url: str = Field(description="Open this in the system browser (not a web view): the patient signs in "
                                           "to their portal there.")
    state: str = Field(description="Keep with the patient's session; the return address must carry the same value.")
    code_verifier: str = Field(description="Keep with the patient's session (secret); send it to /token.")
    expires_in_seconds: int = 600


class TokenRequest(_In):
    provider_id: str = ProviderId
    code: str = Field(min_length=4, max_length=4096)
    code_verifier: str = Field(min_length=43, max_length=128)
    redirect_uri: str = Field(max_length=512)


class RefreshRequest(_In):
    provider_id: str = ProviderId
    refresh_token: str = Token


class TokenResponse(BaseModel):
    status: Literal["success"] = "success"
    request_id: str
    provider_id: str
    access_token: str
    expires_in: int | None
    refresh_token: str | None = Field(description="Store encrypted. None when the server gives none (public client "
                                                  "or the patient chose a one-time share): then the patient signs in "
                                                  "again for new data.")
    scope: str | None
    patient: str | None = Field(description="The patient's id on THIS server. Store with the connection; never "
                                            "show it. Always set by /token; /refresh may leave it out (keep the "
                                            "stored one).")
    client_auth: Literal["private_key_jwt", "public"]


class FetchRequest(_In):
    provider_id: str = ProviderId
    access_token: str = Token
    patient: str = PatientId
    since: dt.date | None = Field(None, description="Only results, reports and notes dated on or after this day. "
                                                    "Use the next_since of the previous fetch.")


class Attachment(BaseModel):
    attachment_id: str = Field(description="Stable: the same file has the same id on every fetch.")
    url: str
    content_type: str | None
    layer0_reads: bool = Field(description="True for PDF and images: send to ingestion. False (HTML, RTF, text, "
                                           "C-CDA notes): keep for the patient to open.")
    title: str | None
    date: str | None
    size: int | None


class ConnectedDocument(BaseModel):
    document_id: str = Field(description="Stable: a later fetch of the same data has the same id: replace, do not "
                                         "add.")
    kind: Literal["report", "lab_results", "vital_signs", "summary"]
    title: str
    date: str | None
    bundle: dict = Field(description="A FHIR R4 Bundle: send it to ingestion as a FHIR file (application/fhir+json).")


class FetchResponse(BaseModel):
    status: Literal["success"] = "success"
    request_id: str
    provider_id: str
    fetched_at: str
    next_since: str = Field(description="Use as `since` next time. 30 days back, because results are often filed "
                                        "days after they are dated; the stable ids remove the overlap.")
    documents: list[ConnectedDocument]
    attachments: list[Attachment]
    skipped: list[str] = Field(description="Searches this server refused or does not offer (not shared by the "
                                           "patient, or not supported).")
    n_resources: int


class AttachmentRequest(_In):
    provider_id: str = ProviderId
    access_token: str = Token
    url: str = Field(max_length=2048)
    content_type: str | None = Field(None, max_length=100)


class DisconnectRequest(_In):
    provider_id: str = ProviderId
    token: str = Token


class DisconnectResponse(BaseModel):
    status: Literal["success"] = "success"
    request_id: str
    revoked: bool = Field(description="True when the server confirmed it ended the access. Delete the stored "
                                      "tokens either way.")
