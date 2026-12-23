"""Reusable HTTP sender with DNS pinning, redirect denial and streamed byte limits."""

import asyncio
import ipaddress
import socket
from collections.abc import Awaitable, Callable
from urllib.parse import urlsplit

import httpx2

from marketpulse_api.providers.free_transport import Response
from marketpulse_api.providers.registry import ErrorCode, ProviderError


async def resolve(host: str) -> tuple[str, ...]:
    addresses = await asyncio.get_running_loop().getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    return tuple(str(item[4][0]) for item in addresses)


class HttpSender:
    """Owner must close this sender. No live calls until explicitly composed/invoked.

    Only fixed endpoints and explicitly allowed feed URLs are usable. DNS results
    are checked and an IP literal is used for the actual connection, retaining
    hostname verification via SNI. Reject every redirect instead of following it.
    """

    def __init__(
        self,
        *,
        feed_urls: frozenset[str] = frozenset(),
        ollama_url: str = "http://127.0.0.1:11434",
        timeout_seconds: float = 10,
        resolver: Callable[[str], Awaitable[tuple[str, ...]]] = resolve,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        local = urlsplit(ollama_url)
        if (
            local.scheme != "http"
            or local.hostname != "127.0.0.1"
            or local.username
            or local.password
            or local.query
            or local.fragment
            or local.path not in {"", "/"}
            or not 0 < timeout_seconds <= 120
        ):
            raise ValueError("Ollama requires an explicit loopback endpoint")
        self._local = ollama_url.rstrip("/")
        self._feeds, self._resolve = feed_urls, resolver
        self._transport = transport or httpx2.AsyncHTTPTransport(
            retries=0, trust_env=False, limits=httpx2.Limits(max_connections=1)
        )
        self._client = httpx2.AsyncClient(
            trust_env=False,
            follow_redirects=False,
            timeout=timeout_seconds,
            limits=httpx2.Limits(max_connections=1),
            transport=self._transport,
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __call__(
        self, operation: str, parameters: dict[str, object], max_bytes: int
    ) -> Response:
        values = dict(parameters)
        if operation == "rss.feed":
            url = str(values.pop("url", ""))
            if url not in self._feeds:
                raise ProviderError(ErrorCode.PERMISSION)
        elif operation == "gdelt.articles":
            url = "https://api.gdeltproject.org/api/v2/doc/doc"
        elif operation == "alphavantage.daily":
            url = "https://www.alphavantage.co/query"
        elif operation in {"ollama.generate", "ollama.embed"}:
            url = self._local + (
                "/api/generate" if operation.endswith("generate") else "/api/embed"
            )
            model = str(values.get("model", ""))
            if "cloud" in model.lower():
                raise ProviderError(ErrorCode.PERMISSION)
        else:
            raise ProviderError(ErrorCode.UNSUPPORTED)
        parts = urlsplit(url)
        local = operation.startswith("ollama.")
        headers = {"Accept-Encoding": "identity"}
        extensions: dict[str, object] = {}
        if not local:
            if (
                parts.scheme != "https"
                or not parts.hostname
                or parts.username
                or parts.password
                or parts.port not in {None, 443}
                or parts.fragment
                or parts.query
                or any(ord(c) < 33 for c in url)
            ):
                raise ProviderError(ErrorCode.PERMISSION)
            addresses = await self._resolve(parts.hostname)
            if not addresses or any(not ipaddress.ip_address(a).is_global for a in addresses):
                raise ProviderError(ErrorCode.PERMISSION)
            address = addresses[0]
            host = f"[{address}]" if ":" in address else address
            headers["Host"] = parts.hostname
            extensions["sni_hostname"] = parts.hostname
            url = f"https://{host}{parts.path}"
        result = None
        error = None
        try:
            # Do not pass secret-bearing URLs to HTTP client logging: issue the
            # request directly through its transport, bypassing client send logs.
            request = self._client.build_request(
                "POST" if local else "GET",
                url,
                headers=headers,
                extensions=extensions,
                json=values if local else None,
                params=None if local else {key: str(value) for key, value in values.items()},
            )
            response = await self._transport.handle_async_request(request)
            try:
                if response.headers.get("content-encoding", "identity") != "identity":
                    raise ValueError("Compressed response forbidden")
                chunks = bytearray()
                async for chunk in response.aiter_bytes():
                    chunks.extend(chunk)
                    if len(chunks) > max_bytes:
                        raise ValueError("Response limit")
                result = Response(
                    response.status_code, bytes(chunks), response.headers.get("retry-after")
                )
            finally:
                await response.aclose()
        except httpx2.TimeoutException:
            error = ErrorCode.TIMEOUT
        except httpx2.RequestError:
            error = ErrorCode.UNAVAILABLE
        except ValueError:
            error = ErrorCode.MALFORMED
        if error is not None:
            raise ProviderError(error)
        if result is None:
            raise ProviderError(ErrorCode.INTERNAL)
        return result
