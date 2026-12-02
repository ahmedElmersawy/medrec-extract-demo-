"""Pure-ASGI middleware: request_id, body-size cap, one access log line per request.

The body cap matters for zero retention: Starlette spools multipart files larger than
`MultiPartParser.spool_max_size` to a temp file on DISK. `main.create_app` raises that limit to
the body cap, and this middleware guarantees no body ever exceeds it.
"""

from __future__ import annotations

import json
import re
import time
import uuid

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app import logs
from app.errors import BodyTooLarge

_SAFE_ID = re.compile(r"^[A-Za-z0-9._-]{8,64}$")


def _request_id(scope: Scope) -> str:
    for k, v in scope.get("headers", []):
        if k == b"x-request-id":
            s = v.decode("latin-1")
            if _SAFE_ID.match(s):
                return s
    return str(uuid.uuid4())


class RequestContextMiddleware:
    def __init__(self, app: ASGIApp, max_body_bytes: int) -> None:
        self.app = app
        self.max_body_bytes = max_body_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        rid = _request_id(scope)
        scope.setdefault("state", {})["request_id"] = rid
        t0 = time.perf_counter()
        status = {"code": 500}

        async def send_wrapper(message: Message) -> None:
            if message["type"] == "http.response.start":
                status["code"] = message["status"]
                message.setdefault("headers", [])
                message["headers"] = list(message["headers"]) + [(b"x-request-id", rid.encode())]
            await send(message)

        try:
            length = dict(scope.get("headers", [])).get(b"content-length", b"")
            if length.isdigit() and int(length) > self.max_body_bytes:
                body = json.dumps({"status": "error", "error_code": "file_too_large",
                                   "message": BodyTooLarge(self.max_body_bytes).detail, "request_id": rid}).encode()
                await send_wrapper({"type": "http.response.start", "status": 413,
                                    "headers": [(b"content-type", b"application/json"),
                                                (b"content-length", str(len(body)).encode())]})
                await send_wrapper({"type": "http.response.body", "body": body})
                return

            received = 0

            async def limited_receive() -> Message:
                nonlocal received
                message = await receive()
                if message["type"] == "http.request":
                    received += len(message.get("body", b""))
                    if received > self.max_body_bytes:
                        raise BodyTooLarge(self.max_body_bytes)
                return message

            await self.app(scope, limited_receive, send_wrapper)
        finally:
            logs.event("request", request_id=rid, method=scope["method"], path=scope["path"], status=status["code"],
                       duration_ms=round((time.perf_counter() - t0) * 1000, 1))
