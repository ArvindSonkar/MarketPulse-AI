"""Single-use gate-authorized HTTPS requests to two exact read/analysis endpoints."""

import asyncio

import httpx2
from pydantic import SecretStr

from marketpulse_api.providers.free_transport import Response
from marketpulse_api.providers.paid_gate import consume_dispatch
from marketpulse_api.providers.registry import ErrorCode, ProviderError


class PaidHttpSender:
    def __init__(self, *, transport: httpx2.AsyncBaseTransport | None = None) -> None:
        self._transport = transport or httpx2.AsyncHTTPTransport(
            retries=0, trust_env=False, limits=httpx2.Limits(max_connections=1)
        )
        self._client = httpx2.AsyncClient(
            transport=self._transport, trust_env=False, follow_redirects=False, timeout=10
        )
        self._lock = asyncio.Lock()

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __call__(
        self, operation: str, body: dict[str, object], credential: SecretStr
    ) -> Response:
        consume_dispatch(operation, body, credential)
        routes = {
            "openai.responses": ("POST", "https://api.openai.com/v1/responses"),
            "groww.quote": ("GET", "https://api.groww.in/v1/live-data/quote"),
        }
        if operation not in routes or self._lock.locked():
            raise ProviderError(ErrorCode.PERMISSION)
        method, url = routes[operation]
        headers = {
            "Authorization": "Bearer " + credential.get_secret_value(),
            "Accept": "application/json",
            "Accept-Encoding": "identity",
        }
        if operation == "groww.quote":
            if set(body) != {"exchange", "segment", "trading_symbol"} or body["segment"] != "CASH":
                raise ProviderError(ErrorCode.PERMISSION)
            headers["X-API-VERSION"] = "1.0"
        result = None
        code = None
        async with self._lock:
            try:
                request = self._client.build_request(
                    method,
                    url,
                    headers=headers,
                    json=body if method == "POST" else None,
                    params={k: str(v) for k, v in body.items()} if method == "GET" else None,
                )
                # Direct transport avoids client request logging; never enable wire logs.
                response = await self._transport.handle_async_request(request)
                try:
                    if response.headers.get("content-encoding", "identity") != "identity":
                        raise ValueError("Compressed paid response denied")
                    raw = bytearray()
                    async for chunk in response.aiter_bytes():
                        raw.extend(chunk)
                        if len(raw) > 1048576:
                            raise ValueError("Paid response limit")
                    result = Response(
                        response.status_code, bytes(raw), response.headers.get("retry-after")
                    )
                finally:
                    await response.aclose()
            except httpx2.TimeoutException:
                code = ErrorCode.TIMEOUT
            except httpx2.RequestError:
                code = ErrorCode.UNAVAILABLE
            except ValueError:
                code = ErrorCode.MALFORMED
        if code is not None:
            raise ProviderError(code)
        if result is None:
            raise ProviderError(ErrorCode.INTERNAL)
        return result
