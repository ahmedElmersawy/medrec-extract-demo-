"""Email intake: a raw email (RFC 822 / .eml bytes) -> its report attachments. Works with any inbound-email
provider that can POST the raw message (Cloudflare Email Workers, Amazon SES, Mailgun, SendGrid Inbound Parse
with "raw"). The service only RECEIVES email; it never sends any.

- Every attachment, including ones inside a forwarded email (message/rfc822), is a separate document.
- Only supported types are kept (detected from the bytes); small inline pictures (logos, signatures) are skipped.
- The email's own text, addresses and subject are never read into the output and never logged.
- The sender check (SPF / DKIM / DMARC) is copied from the TOP Authentication-Results header, which the
  receiving provider adds; it is only trustworthy when that provider is ours.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from email import message_from_bytes, policy
from email.message import EmailMessage

from app.errors import ServiceError
from app.services.filetype import sniff

READABLE = {"pdf", "docx", "jpeg", "png", "webp", "tiff", "heif", "avif", "fhir", "apple_health"}
AUTH_RE = re.compile(r"\b(spf|dkim|dmarc)=([a-z]+)", re.IGNORECASE)


@dataclass
class EmailParts:
    attachments: list[tuple[int, bytes]] = field(default_factory=list)  # (position among all attachments, bytes)
    skipped: int = 0
    auth: dict[str, str] = field(default_factory=dict)


def read_email(raw: bytes, *, max_attachments: int, min_inline_bytes: int) -> EmailParts:
    if not raw.strip():
        raise ServiceError("empty_file", "The email is empty.")
    try:
        msg = message_from_bytes(raw, policy=policy.default)
    except Exception as e:
        raise ServiceError("corrupt_file", "The email could not be read.") from e
    if not isinstance(msg, EmailMessage) or not msg.keys():
        raise ServiceError("corrupt_file", "The email could not be read.")
    out = EmailParts()
    top = msg.get_all("Authentication-Results") or []
    if top:
        for k, v in AUTH_RE.findall(str(top[0])):
            out.auth.setdefault(k.lower(), v.lower())
    n = 0
    for part in msg.walk():
        if part.is_multipart() or part.get_content_maintype() == "message":
            continue
        disposition = part.get_content_disposition()  # attachment | inline | None
        is_body_text = part.get_content_maintype() == "text" and disposition != "attachment"
        if is_body_text:
            continue
        try:
            data = part.get_payload(decode=True) or b""
        except Exception:  # noqa: BLE001 (a broken part is skipped)
            data = b""
        if not data:
            continue
        n += 1
        kind = sniff(data)
        small_inline = disposition != "attachment" and kind in {"jpeg", "png", "webp", "heif", "avif"} \
            and len(data) < min_inline_bytes
        if kind not in READABLE or small_inline:
            out.skipped += 1
            continue
        if len(out.attachments) >= max_attachments:
            raise ServiceError("too_many_files", f"The email has more than {max_attachments} report attachments.")
        out.attachments.append((n, data))
    if not out.attachments:
        raise ServiceError("no_attachments", "The email has no report attached (PDF, Word, photo or FHIR file).")
    return out
