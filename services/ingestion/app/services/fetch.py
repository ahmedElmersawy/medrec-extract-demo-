"""Safe download of a pre-signed URL for /ingest-document (SSRF rules, correction 5).

- https only, default port only, no credentials in the URL, no IP-literal hosts;
- host must match ALLOWED_URL_HOSTS (`*.example.com` = any subdomain, else exact match);
- every resolved address must be public (no private, loopback, link-local such as 169.254.169.254,
  reserved, multicast or unspecified ranges);
- redirects are followed manually, at most FETCH_MAX_REDIRECTS, and only to the SAME host
  (each hop is re-checked);
- streamed in memory with a byte cap and a timeout.
The URL (it carries a signature) is never logged or echoed in errors.

- DNS is resolved ONCE: the checked public address is the one the connection uses (no DNS-rebinding window).
  TLS still verifies the certificate against the hostname (SNI), so pinning the address cannot weaken it.
"""

from __future__ import annotations

import ipaddress
import socket
from collections.abc import Callable
from urllib.parse import urljoin, urlsplit

import httpcore
import httpx

from app.config import Settings
from app.errors import ServiceError

Resolver = Callable[[str], list[str]]


def resolve_host(host: str) -> list[str]:
    try:
        infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
    except socket.gaierror as e:
        raise ServiceError("fetch_failed", "The file host could not be resolved.") from e
    return sorted({i[4][0] for i in infos})


def host_allowed(host: str, allowed: list[str]) -> bool:
    host = host.lower().rstrip(".")
    for pat in allowed:
        if pat.startswith("*."):
            if host.endswith(pat[1:]) and len(host) > len(pat) - 1:
                return True
        elif host == pat:
            return True
    return False


def _is_public(addr: str) -> bool:
    ip = ipaddress.ip_address(addr)
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return ip.is_global and not (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved
                                 or ip.is_multicast or ip.is_unspecified)


class _PinnedBackend(httpcore.SyncBackend):
    """Connects to the address that passed the public-address check, never to a second DNS answer."""

    def __init__(self, pins: dict[str, str]) -> None:
        self.pins = pins

    def connect_tcp(self, host, port, timeout=None, local_address=None, socket_options=None):  # noqa: ANN001,ANN201
        h = host.decode() if isinstance(host, bytes) else host
        if h.lower() not in self.pins:  # cannot happen: every hop is checked first; fail closed anyway
            raise httpcore.ConnectError("host was not checked")
        return super().connect_tcp(self.pins[h.lower()], port, timeout=timeout, local_address=local_address,
                                   socket_options=socket_options)


def pinned_transport(pins: dict[str, str]) -> httpx.HTTPTransport:
    t = httpx.HTTPTransport(retries=0)
    t._pool._network_backend = _PinnedBackend(pins)  # httpx exposes no public hook for the TCP connect
    return t


def check_url(url: str, settings: Settings, resolver: Resolver, pins: dict[str, str] | None = None,
              *, any_public_host: bool = False) -> str:
    """Validate one URL; returns its host and records the checked address in `pins`.
    `any_public_host` skips the ALLOWED_URL_HOSTS list (health-link servers can be anywhere); every other
    rule still applies. Raises ServiceError (400 url_not_allowed)."""
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError as e:
        raise ServiceError("url_not_allowed", "The file URL is malformed.") from e
    if parts.scheme != "https":
        raise ServiceError("url_not_allowed", "Only https URLs are allowed.")
    if parts.username or parts.password:
        raise ServiceError("url_not_allowed", "Credentials in the URL are not allowed.")
    if port not in (None, 443):
        raise ServiceError("url_not_allowed", "Only the default https port is allowed.")
    host = (parts.hostname or "").lower()
    try:
        ipaddress.ip_address(host)
        raise ServiceError("url_not_allowed", "IP-address hosts are not allowed.")
    except ValueError:
        pass
    if not host or not (any_public_host or host_allowed(host, settings.allowed_hosts)):
        raise ServiceError("url_not_allowed", "The file host is not on the allowlist.")
    addrs = resolver(host)
    if not addrs or not all(_is_public(a) for a in addrs):
        raise ServiceError("url_not_allowed", "The file host resolves to a non-public address.")
    if pins is not None:
        pins.setdefault(host, addrs[0])
    return host


def fetch_bytes(url: str, settings: Settings, *, resolver: Resolver = resolve_host,
                transport: httpx.BaseTransport | None = None) -> bytes:
    pins: dict[str, str] = {}
    first_host = check_url(url, settings, resolver, pins)
    timeout = httpx.Timeout(settings.fetch_timeout_seconds)
    try:
        with httpx.Client(follow_redirects=False, timeout=timeout,
                          transport=transport or pinned_transport(pins)) as client:
            for _hop in range(settings.fetch_max_redirects + 1):
                with client.stream("GET", url) as resp:
                    if resp.is_redirect:
                        nxt = urljoin(url, resp.headers.get("location", ""))
                        if check_url(nxt, settings, resolver, pins) != first_host:
                            raise ServiceError("url_not_allowed", "Redirects to another host are not allowed.")
                        url = nxt
                        continue
                    if resp.status_code != 200:
                        raise ServiceError("fetch_failed", f"The file host answered HTTP {resp.status_code}.")
                    declared = resp.headers.get("content-length", "")
                    if declared.isdigit() and int(declared) > settings.max_file_bytes:
                        raise ServiceError("file_too_large", f"The file exceeds {settings.max_file_mb:g} MB.")
                    buf = bytearray()
                    for chunk in resp.iter_bytes(64 * 1024):
                        buf += chunk
                        if len(buf) > settings.max_file_bytes:
                            raise ServiceError("file_too_large", f"The file exceeds {settings.max_file_mb:g} MB.")
                    return bytes(buf)
            raise ServiceError("url_not_allowed", "Too many redirects.")
    except httpx.TimeoutException as e:
        raise ServiceError("fetch_timeout", "Downloading the file timed out.") from e
    except httpx.HTTPError as e:
        raise ServiceError("fetch_failed", "Downloading the file failed.") from e


def public_request(method: str, url: str, settings: Settings, *, json_body: dict | None = None,
                   max_bytes: int, headers: dict[str, str] | None = None, resolver: Resolver = resolve_host,
                   transport: httpx.BaseTransport | None = None) -> tuple[bytes, str]:
    """One GET/POST to any PUBLIC https host (health links, card issuers' keys): same SSRF rules as
    fetch_bytes except the host allowlist; no redirects; byte cap; timeout. Returns (body, content type)."""
    pins: dict[str, str] = {}
    check_url(url, settings, resolver, pins, any_public_host=True)
    try:
        with httpx.Client(follow_redirects=False, timeout=httpx.Timeout(settings.fetch_timeout_seconds),
                          transport=transport or pinned_transport(pins)) as client:
            with client.stream(method, url, json=json_body, headers=headers) as resp:
                if resp.status_code != 200:
                    raise ServiceError("fetch_failed", f"The link's server answered HTTP {resp.status_code}.")
                buf = bytearray()
                for chunk in resp.iter_bytes(64 * 1024):
                    buf += chunk
                    if len(buf) > max_bytes:
                        raise ServiceError("file_too_large", "The linked data is too large.")
                return bytes(buf), resp.headers.get("content-type", "").split(";")[0].strip().lower()
    except httpx.TimeoutException as e:
        raise ServiceError("fetch_timeout", "The link's server did not answer in time.") from e
    except httpx.HTTPError as e:
        raise ServiceError("fetch_failed", "The link's server could not be reached.") from e
