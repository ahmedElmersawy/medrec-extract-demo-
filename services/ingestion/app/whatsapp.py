"""WhatsApp Business bot (Cloud API webhook). OFF unless WHATSAPP_ENABLED=true.

Status: ON HOLD. Meta's WhatsApp Business policy restricts health information; get legal sign-off before
turning this on. Built so it is ready, not so it is used.

Flow: a patient sends a PDF or photo to the business number -> Meta calls POST /webhooks/whatsapp (signed with
the app secret) -> we answer 200 at once, then in the background download the media from Meta, run the same
pipeline, and POST the JSON to WHATSAPP_RESULT_URL (our backend, which maps the sender to an account).
No health content is ever sent back into WhatsApp: the optional reply only says the file was received.
The sender's phone number goes to the backend only; it is never logged.
"""

from __future__ import annotations

import hashlib
import hmac
import json

import httpx
from fastapi import APIRouter, BackgroundTasks, Query, Request
from fastapi.responses import PlainTextResponse, Response

from medrec import consent as consent_rules
from app import logs
from app.config import Settings
from app.errors import ServiceError
from app.pipeline import process_document_pipeline
from app.services.fetch import public_request

MEDIA_HOSTS = (".fbsbx.com", ".facebook.com", ".whatsapp.net", ".fbcdn.net")
REPLY = "Received. Open the Medical Records app to see it."

router = APIRouter(prefix="/webhooks/whatsapp", tags=["whatsapp (off by default)"], include_in_schema=False)


def _secret(v) -> str:
    return v.get_secret_value() if v is not None else ""


@router.get("")
def verify(mode: str = Query("", alias="hub.mode"), token: str = Query("", alias="hub.verify_token"),
           challenge: str = Query("", alias="hub.challenge"), request: Request = None):  # type: ignore[assignment]
    expected = _secret(request.app.state.settings.whatsapp_verify_token)
    if mode == "subscribe" and expected and hmac.compare_digest(token, expected):
        return PlainTextResponse(challenge)
    return Response(status_code=403)


def signature_ok(body: bytes, header: str, secret: str) -> bool:
    if not secret or not header.startswith("sha256="):
        return False
    good = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(header[7:], good)


def media_messages(payload: dict) -> list[dict]:
    """[{wa_id, message_id, media_id, phone_number_id}] for every document/image message."""
    out = []
    for entry in payload.get("entry", []) or []:
        for change in (entry or {}).get("changes", []) or []:
            value = (change or {}).get("value") or {}
            phone_id = (value.get("metadata") or {}).get("phone_number_id")
            for m in value.get("messages", []) or []:
                kind = (m or {}).get("type")
                if kind in ("document", "image") and isinstance(m.get(kind), dict) and m[kind].get("id"):
                    out.append({"wa_id": m.get("from"), "message_id": m.get("id"), "media_id": m[kind]["id"],
                                "phone_number_id": phone_id})
    return out


@router.post("")
async def receive(request: Request, background: BackgroundTasks) -> Response:
    settings: Settings = request.app.state.settings
    body = await request.body()
    if not signature_ok(body, request.headers.get("x-hub-signature-256", ""), _secret(settings.whatsapp_app_secret)):
        return Response(status_code=401)
    try:
        items = media_messages(json.loads(body))
    except (ValueError, AttributeError, TypeError):
        return Response(status_code=400)
    logs.event("whatsapp_webhook", request_id=request.state.request_id, media_messages=len(items))
    for it in items:
        background.add_task(handle_media, request.app, it, request.state.request_id)
    return Response(status_code=200)  # Meta needs a fast 200 or it retries


def _graph(app) -> tuple[Settings, dict[str, str], object]:
    s: Settings = app.state.settings
    return s, {"Authorization": f"Bearer {_secret(s.whatsapp_access_token)}"}, app.state.whatsapp_http


def download_media(app, media_id: str) -> bytes:
    s, auth, http = _graph(app)
    meta = http("GET", f"{s.whatsapp_graph_url}/{media_id}", s, headers=auth, max_bytes=64 * 1024)[0]
    url = json.loads(meta).get("url", "")
    host = (httpx.URL(url).host if url.startswith("https://") else "").lower()
    if not any(host.endswith(h) for h in MEDIA_HOSTS):
        raise ServiceError("url_not_allowed", "The media URL is not a WhatsApp host.")
    return http("GET", url, s, headers=auth, max_bytes=s.max_file_bytes)[0]


def _consent(s) -> frozenset[str]:  # noqa: ANN001
    """The consent the patient gave when linking WhatsApp (WHATSAPP_CONSENT); unreadable -> none (fail closed)."""
    try:
        return consent_rules.parse(s.whatsapp_consent)
    except consent_rules.ConsentError:
        return frozenset()


def handle_media(app, it: dict, request_id: str) -> None:
    s, auth, http = _graph(app)
    out: dict = {"source": "whatsapp", "wa_id": it["wa_id"], "message_id": it["message_id"]}
    try:
        data = download_media(app, it["media_id"])
        res = process_document_pipeline(data, settings=s, provider=app.state.provider, choice=app.state.choice,
                                        request_id=request_id, document_id=it["message_id"], include_raw_text=False,
                                        profile="v1.1", consent=_consent(s))
        out["result"] = res.model_dump()
    except ServiceError as e:
        out["error"] = {"error_code": e.error_code, "message": e.message}
    except Exception as e:  # noqa: BLE001 (fail closed)
        out["error"] = {"error_code": "internal_error", "message": type(e).__name__}
    logs.event("whatsapp_media_processed", request_id=request_id,
               error_code=(out.get("error") or {}).get("error_code", ""))
    if s.whatsapp_result_url:
        try:
            app.state.whatsapp_post(s.whatsapp_result_url, json=out,
                                    headers={"X-Internal-API-Key": _secret(s.internal_api_key)})
        except Exception as e:  # noqa: BLE001 (fail closed)
            logs.event("whatsapp_result_post_failed", request_id=request_id, error_code=type(e).__name__)
    if s.whatsapp_reply and it.get("phone_number_id"):
        try:
            http("POST", f"{s.whatsapp_graph_url}/{it['phone_number_id']}/messages", s, headers=auth,
                 max_bytes=64 * 1024, json_body={"messaging_product": "whatsapp", "to": it["wa_id"],
                                                 "type": "text", "text": {"body": REPLY}})
        except ServiceError:
            logs.event("whatsapp_reply_failed", request_id=request_id)


def default_post(url: str, *, json: dict, headers: dict[str, str]) -> None:
    with httpx.Client(timeout=20) as c:
        c.post(url, json=json, headers=headers).raise_for_status()


def install(app) -> None:
    """Mount the webhook (only when WHATSAPP_ENABLED=true)."""
    app.state.whatsapp_http = public_request  # injectable for tests
    app.state.whatsapp_post = default_post
    app.include_router(router)
