"""Bounded injected free-provider transport; no client creation or network at import."""

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Protocol

from pydantic import Field

from marketpulse_api.providers.contracts import Contract
from marketpulse_api.providers.registry import ErrorCode, ProviderError


class TransportPolicy(Contract):
    timeout_seconds: float = Field(default=10, gt=0, le=120, allow_inf_nan=False)
    min_interval_seconds: float = Field(default=5, ge=0, le=86400, allow_inf_nan=False)
    attempts: int = Field(default=2, ge=1, le=3, strict=True)
    max_bytes: int = Field(default=1048576, ge=1, le=4194304, strict=True)
    max_retry_seconds: float = Field(default=60, gt=0, le=300, allow_inf_nan=False)
    request_limit: int = Field(default=25, ge=1, le=10000, strict=True)


@dataclass(frozen=True, repr=False)
class Response:
    status: int
    body: bytes
    retry_after: str | None = None


class Sender(Protocol):
    """Trusted reusable client boundary. Enforce byte cap while streaming, not after.

    Implementations must disable redirects/proxies, verify TLS, pin validated DNS
    destinations, close each response on cancellation, and never log raw URLs or
    payloads. The owner closes the shared client. No sender is installed by default.
    """

    async def __call__(
        self, operation: str, parameters: dict[str, object], max_bytes: int
    ) -> Response: ...


class FreeTransport:
    def __init__(
        self,
        sender: Sender,
        policy: TransportPolicy,
        *,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        monotonic: Callable[[], float] = time.monotonic,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        jitter: Callable[[], float] = lambda: 0.5,
    ) -> None:
        self._sender, self._policy = sender, policy
        self._sleep, self._monotonic, self._clock, self._jitter = sleep, monotonic, clock, jitter
        self._lock = asyncio.Lock()
        self._next = 0.0
        self._requests = 0

    async def request(
        self,
        operation: str,
        parameters: dict[str, object],
        request_id: str,
        *,
        retry_safe: bool = True,
    ) -> bytes:
        started = self._monotonic()
        outcome = "cancelled"
        try:
            if self._lock.locked():
                raise ProviderError(ErrorCode.RATE_LIMITED)
            result = await self._request(operation, parameters, retry_safe)
            outcome = "success"
            return result
        except ProviderError as error:
            outcome = error.code.value
            raise
        finally:
            logging.getLogger(__name__).info(
                "provider.request",
                extra={
                    "operation": operation,
                    "correlation_id": request_id,
                    "outcome": outcome,
                    "latency_seconds": self._monotonic() - started,
                },
            )

    async def _request(
        self, operation: str, parameters: dict[str, object], retry_safe: bool
    ) -> bytes:
        # One in-flight request per shared transport. Cancellation releases this lock.
        async with self._lock:
            code = ErrorCode.UNAVAILABLE
            attempts = self._policy.attempts if retry_safe else 1
            for attempt in range(attempts):
                if self._requests >= self._policy.request_limit:
                    raise ProviderError(ErrorCode.RATE_LIMITED)
                await self._sleep(max(0, self._next - self._monotonic()))
                self._next = self._monotonic() + self._policy.min_interval_seconds
                self._requests += 1
                response = None
                try:
                    async with asyncio.timeout(self._policy.timeout_seconds):
                        response = await self._sender(operation, parameters, self._policy.max_bytes)
                except TimeoutError:
                    code = ErrorCode.TIMEOUT
                except ProviderError as error:
                    code = error.code
                except (ConnectionError, OSError):
                    code = ErrorCode.UNAVAILABLE
                except Exception:
                    code = ErrorCode.INTERNAL
                delay = min(
                    2**attempt + max(0, min(1, self._jitter())), self._policy.max_retry_seconds
                )
                if response is not None:
                    if len(response.body) > self._policy.max_bytes:
                        raise ProviderError(ErrorCode.MALFORMED)
                    if response.status == 200:
                        return response.body
                    code = {
                        401: ErrorCode.AUTHENTICATION,
                        403: ErrorCode.PERMISSION,
                        404: ErrorCode.UNAVAILABLE,
                        429: ErrorCode.RATE_LIMITED,
                    }.get(
                        response.status,
                        ErrorCode.UNAVAILABLE if response.status >= 500 else ErrorCode.MALFORMED,
                    )
                    if response.retry_after is not None:
                        parsed = self._retry_after(response.retry_after)
                        if parsed is None or parsed > self._policy.max_retry_seconds:
                            self._next = max(
                                self._next,
                                self._monotonic() + (parsed or self._policy.max_retry_seconds),
                            )
                            break
                        delay = max(delay, parsed)
                    if response.status not in {429, 502, 503, 504}:
                        break
                if code not in {ErrorCode.TIMEOUT, ErrorCode.UNAVAILABLE, ErrorCode.RATE_LIMITED}:
                    break
                self._next = max(self._next, self._monotonic() + delay)
            raise ProviderError(code)

    def _retry_after(self, value: str) -> float | None:
        try:
            if value.isdigit():
                return float(value)
            stamp = parsedate_to_datetime(value)
            if stamp.utcoffset() is None:
                return None
            return max(0, (stamp - self._clock()).total_seconds())
        except (ValueError, TypeError, OverflowError):
            return None
