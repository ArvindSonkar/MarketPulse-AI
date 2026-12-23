"""Injected contract facade: one selected provider, no retries or fallback."""

from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from decimal import Decimal

from pydantic import ValidationError

from marketpulse_api.config import ConfigurationError, Settings
from marketpulse_api.providers.budget import BudgetLedger, valid_money
from marketpulse_api.providers.contracts import (
    AnalysisProvider,
    Capability,
    EmbeddingsProvider,
    Envelope,
    MarketProvider,
    MarketQuery,
    NewsProvider,
    NewsQuery,
    Query,
    TextQuery,
)
from marketpulse_api.providers.paid_gate import GuardedAdapter
from marketpulse_api.providers.registry import (
    CapabilityRegistry,
    ErrorCode,
    ProviderError,
    map_error,
    parse_response,
)


@dataclass(frozen=True, repr=False)
class Binding:
    """Already constructed, inert adapters. Constructors must never perform I/O.

    Paid bounds include every possible charge for one invocation. Adapter retries
    are prohibited: every new attempt must pass through this facade again.
    """

    market: MarketProvider | None = None
    news: NewsProvider | None = None
    analysis: AnalysisProvider | None = None
    embeddings: EmbeddingsProvider | None = None
    upper_bound_inr: Decimal | None = None


class ProviderFactory:
    """Implements all four P2-T01 protocols without exposing unguarded adapters."""

    def __init__(
        self,
        settings: Settings,
        registry: CapabilityRegistry,
        bindings: Mapping[str, Binding],
        *,
        run_id: str | None = None,
        ledger: BudgetLedger | None = None,
    ) -> None:
        validated = None
        try:
            validated = Settings.model_validate(settings.model_dump())
        except ValidationError:
            pass
        if validated is None:
            raise ConfigurationError("Invalid provider configuration")
        self._settings = validated
        self._registry = registry
        self._bindings = dict(bindings)
        self._run_id = run_id
        self._ledger = ledger

    async def market_data(self, query: MarketQuery) -> Envelope:
        return await self._execute(
            Capability.MARKET,
            query,
            lambda b: b.market.market_data(query) if b.market else self._unsupported(),
        )

    async def news(self, query: NewsQuery) -> Envelope:
        return await self._execute(
            Capability.NEWS,
            query,
            lambda b: b.news.news(query) if b.news else self._unsupported(),
        )

    async def analyze(self, query: TextQuery) -> Envelope:
        return await self._execute(
            Capability.ANALYSIS,
            query,
            lambda b: b.analysis.analyze(query) if b.analysis else self._unsupported(),
        )

    async def embed(self, query: TextQuery) -> Envelope:
        return await self._execute(
            Capability.EMBEDDINGS,
            query,
            lambda b: b.embeddings.embed(query) if b.embeddings else self._unsupported(),
        )

    async def _unsupported(self) -> Envelope:
        raise ProviderError(ErrorCode.UNSUPPORTED)

    async def _execute(
        self,
        capability: Capability,
        query: Query,
        invoke: Callable[[Binding], Awaitable[Envelope]],
    ) -> Envelope:
        settings = self._settings
        provider_id = {
            Capability.MARKET: settings.market_data_provider,
            Capability.NEWS: settings.news_provider,
            Capability.ANALYSIS: settings.llm_provider,
            Capability.EMBEDDINGS: settings.embedding_provider,
        }[capability]
        identity = self._registry.require(provider_id, capability)
        binding = self._bindings.get(provider_id)
        if binding is None:
            raise ProviderError(ErrorCode.UNAVAILABLE)
        ticket = None
        ledger = self._ledger
        target = {
            Capability.MARKET: binding.market,
            Capability.NEWS: binding.news,
            Capability.ANALYSIS: binding.analysis,
            Capability.EMBEDDINGS: binding.embeddings,
        }[capability]
        guarded = isinstance(target, GuardedAdapter)
        if guarded and isinstance(target, GuardedAdapter):
            if not target.gate.matches(settings, ledger, self._run_id):
                raise ProviderError(ErrorCode.PERMISSION)
        if provider_id in {"openai", "groww"} and not guarded:
            credential = (
                settings.openai_api_key if provider_id == "openai" else settings.groww_access_token
            )
            bound = binding.upper_bound_inr
            if (
                not settings.paid_providers_enabled
                or not settings.paid_api_calls_approved
                or credential is None
                or not credential.get_secret_value().strip()
                or ledger is None
                or self._run_id is None
                or bound is None
                or not valid_money(bound)
            ):
                raise ProviderError(ErrorCode.PERMISSION)
            ticket = ledger.reserve(self._run_id, provider_id, bound, settings.paid_api_budget_inr)
        code = None
        result = None
        try:
            raw = await invoke(binding)
            result = parse_response(raw.model_dump() if isinstance(raw, Envelope) else raw)
            if (
                result.provider != identity
                or result.capability != capability
                or not result.provenance.available_as_of(query.as_of)
            ):
                code = ErrorCode.MALFORMED
        except ProviderError as error:
            code = error.code
        except Exception as error:
            code = map_error(error).code
        finally:
            if ticket is not None and ledger is not None:
                # No billing receipts exist yet. Retain the full bound even on
                # success, exception or cancellation; never assume a free failure.
                ledger.settle(ticket)
        if code is not None:
            raise ProviderError(code)
        if result is None:
            raise ProviderError(ErrorCode.INTERNAL)
        return result
