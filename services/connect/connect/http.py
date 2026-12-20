"""Calls to EHR servers, with the same rules as Layer 0's file download (services/ingestion/app/services/fetch.py).

- https on the default port, no credentials in the URL, no IP-literal hosts;
- every resolved address must be public; DNS is resolved once and that address is the one connected to;
- FHIR reads go only to the host of a FHIR server on the directory (the allowlist); the sign-in and token
  addresses are the ones that server itself publishes in /.well-known/smart-configuration;
- no redirects followed except to the same host, a byte cap on every answer, a timeout.
URLs, tokens and answers are never logged.
"""

from __future__ import annotations

import ipaddress
import socket
from collections.abc import Callable
from urllib.parse import urljoin, urlsplit

import httpcore
import httpx

from connect.errors import ServiceError

Resolver = Callable[[str], list[str]]
MAX_JSON_BYTES = 64 * 1024 * 1024  # one FHIR page; Epic pages are far smaller


def resolve_host(host: str) -> list[str]:
    try:
        infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
    except socket.gaierror as e:
        raise ServiceError("provider_unavailable", "The health system's server could not be found.") from e
    return sorted({i[4][0] for i in infos})


def _is_public(addr: str) -> bool:
    ip = ipaddress.ip_address(addr)
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return ip.is_global and not (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved
                                 or ip.is_multicast or ip.is_unspecified)


class _PinnedBackend(httpcore.SyncBackend):
    def __init__(self, pins: dict[str, str]) -> None:
        self.pins = pins

    def connect_tcp(self, host, port, timeout=None, local_address=None, socket_options=None):
        h = (host.decode() if isinstance(host, bytes) else host).lower()
        if h not in self.pins:  # every URL is checked first; fail closed anyway
            raise httpcore.ConnectError("host was not checked")
        return super().connect_tcp(self.pins[h], port, timeout=timeout, local_address=local_address,
                                   socket_options=socket_options)


def host_of(url: str) -> str:
    return (urlsplit(url).hostname or "").lower()


class Http:
    def __init__(self, timeout: float, resolver: Resolver = resolve_host) -> None:
        self.timeout = timeout
        self.resolver = resolver

    def check(self, url: str, pins: dict[str, str], allowed_hosts: frozenset[str] | None = None) -> str:
        try:
            parts = urlsplit(url)
            port = parts.port
        except ValueError as e:
            raise ServiceError("provider_error", "The health system gave a malformed address.") from e
        host = (parts.hostname or "").lower()
        if parts.scheme != "https" or parts.username or parts.password or port not in (None, 443) or not host:
            raise ServiceError("provider_error", "The health system gave an address that is not allowed.")
        try:
            ipaddress.ip_address(host)
            raise ServiceError("provider_error", "The health system gave an address that is not allowed.")
        except ValueError:
            pass
        if allowed_hosts is not None and host not in allowed_hosts:
            raise ServiceError("provider_error", "That server is not on the list of health systems.")
        if host not in pins:
            addrs = self.resolver(host)
            if not addrs or not all(_is_public(a) for a in addrs):
                raise ServiceError("provider_error", "The health system's server is not on the public internet.")
            pins[host] = addrs[0]
        return host

    def request(self, method: str, url: str, *, headers: dict[str, str] | None = None,
                data: dict[str, str] | None = None, allowed_hosts: frozenset[str] | None = None,
                max_bytes: int = MAX_JSON_BYTES) -> httpx.Response:
        """One call; same-host redirects (at most 3) are followed. The body is read up to max_bytes."""
        pins: dict[str, str] = {}
        first = self.check(url, pins, allowed_hosts)
        t = httpx.HTTPTransport(retries=0)
        t._pool._network_backend = _PinnedBackend(pins)  # httpx exposes no public hook for the TCP connect
        try:
            with httpx.Client(transport=t, timeout=self.timeout, follow_redirects=False) as c:
                for _ in range(4):
                    req = c.build_request(method, url, headers=headers, data=data)
                    r = c.send(req, stream=True)
                    try:
                        if r.is_redirect and method == "GET":
                            nxt = urljoin(url, r.headers.get("location", ""))
                            if self.check(nxt, pins, allowed_hosts) != first:
                                raise ServiceError("provider_error", "The health system redirected to another "
                                                                     "server.")
                            url = nxt
                            continue
                        n = int(r.headers.get("content-length") or 0)
                        if n > max_bytes:
                            raise ServiceError("attachment_too_large", "The health system's answer is too large.")
                        body = bytearray()
                        for chunk in r.iter_bytes():
                            body += chunk
                            if len(body) > max_bytes:
                                raise ServiceError("attachment_too_large", "The health system's answer is too "
                                                                           "large.")
                        kept = {k: v for k, v in r.headers.items()  # the body is already decoded
                                if k.lower() not in ("content-encoding", "content-length", "transfer-encoding")}
                        return httpx.Response(r.status_code, headers=kept, content=bytes(body), request=req)
                    finally:
                        r.close()
                raise ServiceError("provider_error", "The health system redirected too many times.")
        except httpx.TimeoutException as e:
            raise ServiceError("provider_unavailable", "The health system did not answer in time; try again "
                                                       "later.") from e
        except httpx.HTTPError as e:
            raise ServiceError("provider_unavailable", "The health system could not be reached; try again "
                                                       "later.") from e
