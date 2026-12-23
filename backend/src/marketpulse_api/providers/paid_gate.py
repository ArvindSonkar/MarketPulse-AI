"""Paid adapters own their gate; no public invocation can skip reservation."""

import asyncio
import logging
import time
from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Protocol

from pydantic import SecretStr

from marketpulse_api.config import Settings
from marketpulse_api.providers.budget import BudgetLedger
from marketpulse_api.providers.contracts import Analysis, Capability, Envelope, Query
from marketpulse_api.providers.free_transport import Response
from marketpulse_api.providers.registry import ErrorCode, ProviderError, map_error


@dataclass(repr=False)
class _Dispatch:
    operation: str
    body: dict[str, object]
    credential: SecretStr
    consumed: bool = False


_dispatch: ContextVar[_Dispatch | None] = ContextVar("paid_dispatch", default=None)


def consume_dispatch(operation: str, body: dict[str, object], credential: SecretStr) -> None:
    """Internal single-use authority for the concrete HTTP boundary; not a public approval API."""
    permit = _dispatch.get()
    if (
        permit is None
        or permit.consumed
        or permit.operation != operation
        or permit.body is not body
        or permit.credential is not credential
    ):
        raise ProviderError(ErrorCode.PERMISSION)
    permit.consumed = True


class PaidSender(Protocol):
    """Injected single-attempt client. No live implementation is composed by default.

    Must bound response streaming, close on cancellation, forbid redirects and SDK
    retries, and keep credentials/requests out of logs. Trusted composition owns it.
    """

    async def __call__(
        self, operation: str, body: dict[str, object], credential: SecretStr
    ) -> Response: ...


class PaidGate:
    def __init__(
        self,
        settings: Settings,
        ledger: BudgetLedger,
        run_id: str,
        clock: Callable[[], datetime],
        *,
        timeout_seconds: float = 10,
    ) -> None:
        if not 0 < timeout_seconds <= 120:
            raise ValueError("Invalid paid timeout")
        self.settings, self.ledger, self.run_id = settings, ledger, run_id
        self.clock, self.timeout = clock, timeout_seconds

    def matches(self, settings: Settings, ledger: BudgetLedger | None, run_id: str | None) -> bool:
        return self.settings == settings and self.ledger is ledger and self.run_id == run_id

    async def execute(
        self,
        provider: str,
        capability: Capability,
        query: Query,
        bound: Decimal,
        sender: PaidSender,
        operation: str,
        body: dict[str, object],
        parse: Callable[[bytes], tuple[Envelope, Decimal | None]],
    ) -> Envelope:
        settings = self.settings
        expected = {
            ("openai", Capability.ANALYSIS): ("openai.responses", settings.llm_provider),
            ("groww", Capability.MARKET): ("groww.quote", settings.market_data_provider),
        }
        credential = (
            settings.openai_api_key if provider == "openai" else settings.groww_access_token
        )
        if (
            expected.get((provider, capability)) != (operation, provider)
            or capability not in self.ledger.approval.capabilities
            or not settings.paid_providers_enabled
            or not settings.paid_api_calls_approved
            or credential is None
            or not credential.get_secret_value().strip()
        ):
            raise ProviderError(ErrorCode.PERMISSION)
        ticket = self.ledger.reserve(self.run_id, provider, bound, settings.paid_api_budget_inr)
        started = time.monotonic()
        result = None
        actual = None
        code = None
        try:
            async with asyncio.timeout(self.timeout):
                token = _dispatch.set(_Dispatch(operation, body, credential))
                try:
                    response = await sender(operation, body, credential)
                finally:
                    _dispatch.reset(token)
            if len(response.body) > 1048576:
                code = ErrorCode.MALFORMED
            elif response.status != 200:
                code = {
                    400: ErrorCode.MALFORMED,
                    401: ErrorCode.AUTHENTICATION,
                    403: ErrorCode.PERMISSION,
                    404: ErrorCode.UNAVAILABLE,
                    429: ErrorCode.RATE_LIMITED,
                }.get(response.status, ErrorCode.UNAVAILABLE)
            else:
                result, actual = parse(response.body)
                if (
                    result.provider.provider_id != provider
                    or result.capability != capability
                    or not result.provenance.available_as_of(query.as_of)
                ):
                    result, actual, code = None, None, ErrorCode.MALFORMED
        except ProviderError as error:
            code = error.code
        except Exception as error:
            code = map_error(error).code
        finally:
            self.ledger.settle(ticket, actual)
            analysis = (
                result.data if result is not None and isinstance(result.data, Analysis) else None
            )
            logging.getLogger(__name__).info(
                "provider.paid_dispatch",
                extra={
                    "provider": provider,
                    "operation": operation,
                    "correlation_id": query.request_id,
                    "latency_seconds": time.monotonic() - started,
                    "reserved_inr": str(bound),
                    "usage_estimate_inr": str(actual) if actual is not None else None,
                    "model": analysis.model_version if analysis else None,
                    "input_tokens": analysis.input_tokens if analysis else None,
                    "output_tokens": analysis.output_tokens if analysis else None,
                    "settlement": "usage_estimate" if actual is not None else "full_bound_retained",
                    "outcome": code.value if code else ("success" if result else "cancelled"),
                },
            )
        if code is not None:
            raise ProviderError(code)
        if result is None:
            raise ProviderError(ErrorCode.INTERNAL)
        return result


class GuardedAdapter:
    def __init__(self, gate: PaidGate) -> None:
        self.gate = gate
