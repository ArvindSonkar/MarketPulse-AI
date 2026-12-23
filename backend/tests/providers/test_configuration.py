"""Synthetic-only gate acceptance. Spies count every would-be transport invocation."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from decimal import Decimal, localcontext

import pytest
from pydantic import SecretStr, ValidationError

from marketpulse_api.config import ConfigurationError, Settings, load_settings
from marketpulse_api.providers.budget import BudgetLedger, RunApproval
from marketpulse_api.providers.contracts import (
    Analysis,
    Capability,
    Embeddings,
    Envelope,
    Identity,
    MarketData,
    MarketQuery,
    News,
    NewsQuery,
    Provenance,
    TextQuery,
    Value,
)
from marketpulse_api.providers.factory import Binding, ProviderFactory
from marketpulse_api.providers.registry import CapabilityRegistry, ErrorCode, ProviderError

NOW = datetime(2026, 1, 1, tzinfo=UTC)
SECRET = "SYNTHETIC_CREDENTIAL_NEVER_REAL"
TEXT = TextQuery(
    request_id="synthetic.request",
    as_of=NOW,
    input_record_id="synthetic.input",
    text="Synthetic test only",
)


def paid_settings(**changes):
    values = dict(
        llm_provider="openai",
        paid_providers_enabled=True,
        paid_api_calls_approved=True,
        paid_api_budget_inr=Decimal("2"),
        openai_api_key=SecretStr(SECRET),
    )
    values.update(changes)
    return Settings(**values)


def approval(**changes):
    values = dict(
        run_id="synthetic.run",
        provider_ids=frozenset({"openai", "groww"}),
        budget_inr=Decimal("2"),
        expires_at=NOW + timedelta(hours=1),
    )
    values.update(changes)
    return RunApproval(**values)


class SyntheticAdapter:
    def __init__(self, provider="openai", failure=None):
        self.identity = Identity(
            provider_id=provider, version="synthetic.1", capabilities=frozenset(Capability)
        )
        self.calls = 0
        self.failure = failure
        self.time = NOW
        self.started = None
        self.release = None

    async def response(self, data):
        self.calls += 1
        if self.started is not None:
            self.started.set()
            await self.release.wait()
        if self.failure:
            raise self.failure
        return Envelope(
            provider=self.identity,
            capability=Capability(data.kind),
            provenance=Provenance(
                source_id="synthetic.source",
                record_id="synthetic.record",
                revision="1",
                synthetic=True,
                event_time=None,
                observed_at=self.time,
                retrieved_at=self.time,
            ),
            data=data,
        )

    async def analyze(self, query):
        return await self.response(
            Analysis(
                input_record_id=query.input_record_id,
                model_version="synthetic.1",
                summary=Value(status="present", value="Synthetic only"),
            )
        )

    async def embed(self, query):
        return await self.response(
            Embeddings(
                input_record_id=query.input_record_id,
                model_version="synthetic.1",
                dimensions=1,
                vector=Value(status="present", value=(0.0,)),
            )
        )

    async def market_data(self, query):
        return await self.response(
            MarketData(
                instrument_id=query.instrument_id,
                currency="INR",
                price=Value(status="missing"),
                volume=Value(status="missing"),
            )
        )

    async def news(self, query):
        return await self.response(News(headline="Synthetic only", text=Value(status="missing")))


def factory(adapter, *, settings=None, ledger=None, run_id="synthetic.run", bound=Decimal("1")):
    return ProviderFactory(
        settings or paid_settings(),
        CapabilityRegistry([adapter.identity]),
        {
            adapter.identity.provider_id: Binding(
                market=adapter,
                news=adapter,
                analysis=adapter,
                embeddings=adapter,
                upper_bound_inr=bound,
            )
        },
        ledger=ledger,
        run_id=run_id,
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"paid_providers_enabled": False},
        {"paid_api_calls_approved": False},
        {"paid_api_budget_inr": Decimal(0)},
        {"paid_api_budget_inr": Decimal(-1)},
        {"paid_api_budget_inr": Decimal("NaN")},
        {"paid_api_budget_inr": Decimal("Infinity")},
        {"openai_api_key": None},
        {"openai_api_key": SecretStr("  ")},
        {"llm_provider": "unknown"},
        {"market_data_provider": "unknown"},
        {"news_provider": "openai"},
        {"embedding_provider": "invalid"},
        {"trading_mode": "live"},
        {"live_trading_enabled": True},
    ],
)
def test_invalid_settings_fail_before_dispatch(changes):
    adapter = SyntheticAdapter()
    with pytest.raises(ValidationError):
        factory(adapter, settings=paid_settings(**changes))
    assert adapter.calls == 0


@pytest.mark.parametrize(
    "change",
    [
        {"expires_at": NOW},
        {"expires_at": NOW - timedelta(seconds=1)},
        {"provider_ids": frozenset({"groww"})},
        {"run_id": "different.run"},
        {"budget_inr": Decimal("0.5")},
    ],
)
def test_invalid_approval_zero_transport(change):
    adapter = SyntheticAdapter()
    ledger = BudgetLedger(approval(**change), lambda: NOW)
    with pytest.raises(ProviderError, match="permission_denied"):
        asyncio.run(factory(adapter, ledger=ledger).analyze(TEXT))
    assert adapter.calls == 0
    assert ledger.committed_inr == 0


@pytest.mark.parametrize(
    "bound", [None, Decimal(0), Decimal(-1), Decimal("NaN"), Decimal("Infinity"), 1.0]
)
def test_invalid_or_missing_cost_bound_zero_transport(bound):
    adapter = SyntheticAdapter()
    with pytest.raises(ProviderError, match="permission_denied"):
        asyncio.run(
            factory(adapter, ledger=BudgetLedger(approval(), lambda: NOW), bound=bound).analyze(
                TEXT
            )
        )
    assert adapter.calls == 0


def test_environment_flags_do_not_replace_explicit_run_approval():
    adapter = SyntheticAdapter()
    with pytest.raises(ProviderError, match="permission_denied"):
        asyncio.run(factory(adapter).analyze(TEXT))
    assert adapter.calls == 0


def test_free_defaults_all_four_contracts():
    adapters = [SyntheticAdapter(name) for name in ("free", "gdelt_rss", "ollama")]
    service = ProviderFactory(
        Settings(),
        CapabilityRegistry(a.identity for a in adapters),
        {
            a.identity.provider_id: Binding(market=a, news=a, analysis=a, embeddings=a)
            for a in adapters
        },
    )

    async def run():
        return [
            await service.market_data(
                MarketQuery(request_id="s", as_of=NOW, instrument_id="SYNTHETIC")
            ),
            await service.news(NewsQuery(request_id="s", as_of=NOW, topic="Synthetic")),
            await service.analyze(TEXT),
            await service.embed(TEXT),
        ]

    results = asyncio.run(run())
    assert all(r.provenance.synthetic for r in results)
    assert [r.provider.provider_id for r in results] == ["free", "gdelt_rss", "ollama", "ollama"]


def test_free_exhaustion_never_falls_back_to_registered_paid_provider():
    free = SyntheticAdapter("ollama", ProviderError(ErrorCode.RATE_LIMITED))
    paid = SyntheticAdapter()
    service = ProviderFactory(
        Settings(),
        CapabilityRegistry([free.identity, paid.identity]),
        {"ollama": Binding(analysis=free), "openai": Binding(analysis=paid)},
    )
    with pytest.raises(ProviderError, match="rate_limited"):
        asyncio.run(service.analyze(TEXT))
    assert free.calls == 1
    assert paid.calls == 0


def test_shared_budget_across_factories_and_retries():
    adapter = SyntheticAdapter()
    ledger = BudgetLedger(approval(), lambda: NOW)
    first, second = factory(adapter, ledger=ledger), factory(adapter, ledger=ledger)
    assert asyncio.run(first.analyze(TEXT)).provenance.synthetic
    assert asyncio.run(second.analyze(TEXT)).provenance.synthetic
    with pytest.raises(ProviderError, match="permission_denied"):
        asyncio.run(first.analyze(TEXT))
    assert adapter.calls == 2 and ledger.committed_inr == 2


def test_in_flight_reservation_and_cancellation_keep_budget():
    async def run():
        adapter = SyntheticAdapter()
        adapter.started, adapter.release = asyncio.Event(), asyncio.Event()
        ledger = BudgetLedger(approval(budget_inr=Decimal(1)), lambda: NOW)
        service = factory(adapter, ledger=ledger)
        task = asyncio.create_task(service.analyze(TEXT))
        await adapter.started.wait()
        with pytest.raises(ProviderError):
            await service.analyze(TEXT)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert ledger.committed_inr == 1 and adapter.calls == 1
        with pytest.raises(ProviderError):
            await service.analyze(TEXT)

    asyncio.run(run())


def test_threaded_reservations_are_atomic():
    ledger = BudgetLedger(approval(budget_inr=Decimal(3)), lambda: NOW)

    def reserve(_):
        try:
            return ledger.reserve("synthetic.run", "openai", Decimal(1), Decimal(3))
        except ProviderError:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        tickets = list(pool.map(reserve, range(30)))
    assert len([t for t in tickets if t is not None]) == 3
    assert ledger.committed_inr == 3


@pytest.mark.parametrize(
    "error,code",
    [
        (TimeoutError(SECRET), "timeout"),
        (ConnectionError(SECRET), "unavailable"),
        (RuntimeError(SECRET), "internal_error"),
        (ProviderError(ErrorCode.RATE_LIMITED), "rate_limited"),
    ],
)
def test_uncertain_failure_is_charged_and_redacted(error, code):
    adapter = SyntheticAdapter(failure=error)
    ledger = BudgetLedger(approval(), lambda: NOW)
    with pytest.raises(ProviderError, match=code) as caught:
        asyncio.run(factory(adapter, ledger=ledger).analyze(TEXT))
    assert ledger.committed_inr == 1 and adapter.calls == 1
    assert SECRET not in repr(caught.value)
    assert caught.value.__context__ is None


def test_budget_reconciliation_and_duplicate_settlement():
    ledger = BudgetLedger(approval(), lambda: NOW)
    ticket = ledger.reserve("synthetic.run", "openai", Decimal(1), Decimal(2))
    ledger.settle(ticket, Decimal("0.25"))
    assert ledger.committed_inr == Decimal("0.25")
    with pytest.raises(ProviderError):
        ledger.settle(ticket, Decimal(0))
    ticket = ledger.reserve("synthetic.run", "openai", Decimal(1), Decimal(2))
    ledger.settle(ticket)
    assert ledger.committed_inr == Decimal("1.25")


@pytest.mark.parametrize("actual", [Decimal(-1), Decimal("NaN"), Decimal("Infinity"), Decimal(3)])
def test_invalid_accounting_halts_without_refunding(actual):
    ledger = BudgetLedger(approval(), lambda: NOW)
    ticket = ledger.reserve("synthetic.run", "openai", Decimal(1), Decimal(2))
    with pytest.raises(ProviderError):
        ledger.settle(ticket, actual)
    assert ledger.committed_inr == (3 if actual == Decimal(3) else 1)
    with pytest.raises(ProviderError):
        ledger.reserve("synthetic.run", "openai", Decimal(1), Decimal(2))


def test_configuration_cap_and_expiry_rechecked_each_request():
    current = [NOW]
    ledger = BudgetLedger(approval(budget_inr=Decimal(5)), lambda: current[0])
    adapter = SyntheticAdapter()
    service = factory(
        adapter, ledger=ledger, settings=paid_settings(paid_api_budget_inr=Decimal(1))
    )
    asyncio.run(service.analyze(TEXT))
    with pytest.raises(ProviderError):
        asyncio.run(service.analyze(TEXT))
    current[0] += timedelta(hours=2)
    with pytest.raises(ProviderError):
        asyncio.run(factory(adapter, ledger=ledger).analyze(TEXT))
    assert adapter.calls == 1


def test_groww_read_only_market_requires_token_and_approval():
    with pytest.raises(ValidationError):
        paid_settings(market_data_provider="groww")
    settings = paid_settings(market_data_provider="groww", groww_access_token=SecretStr(SECRET))
    adapter = SyntheticAdapter("groww")
    query = MarketQuery(request_id="synthetic", as_of=NOW, instrument_id="SYNTHETIC")
    with pytest.raises(ProviderError):
        asyncio.run(factory(adapter, settings=settings).market_data(query))
    ledger = BudgetLedger(approval(), lambda: NOW)
    result = asyncio.run(factory(adapter, settings=settings, ledger=ledger).market_data(query))
    assert result.provenance.synthetic and adapter.calls == 1


def test_provenance_and_point_in_time_guard():
    adapter = SyntheticAdapter()
    adapter.time = NOW + timedelta(seconds=1)
    with pytest.raises(ProviderError, match="malformed_response"):
        asyncio.run(factory(adapter, ledger=BudgetLedger(approval(), lambda: NOW)).analyze(TEXT))


def test_unknown_missing_and_unsupported_are_explicit():
    service = ProviderFactory(Settings(), CapabilityRegistry(), {})
    with pytest.raises(ProviderError, match="unknown_provider"):
        asyncio.run(service.analyze(TEXT))
    identity = Identity(
        provider_id="ollama", version="synthetic", capabilities={Capability.ANALYSIS}
    )
    service = ProviderFactory(Settings(), CapabilityRegistry([identity]), {})
    with pytest.raises(ProviderError, match="unavailable"):
        asyncio.run(service.analyze(TEXT))
    with pytest.raises(ProviderError, match="unsupported_capability"):
        asyncio.run(service.embed(TEXT))


def test_secret_redaction_in_settings_and_failure_context(monkeypatch):
    settings = paid_settings()
    assert SECRET not in repr(settings) + settings.model_dump_json()
    monkeypatch.setenv("LLM_PROVIDER", SECRET)
    with pytest.raises(ConfigurationError) as caught:
        load_settings()
    assert SECRET not in str(caught.value)
    assert caught.value.__context__ is None


@pytest.mark.parametrize(
    "changes",
    [
        {"budget_inr": Decimal(0)},
        {"budget_inr": Decimal("NaN")},
        {"provider_ids": frozenset()},
        {"expires_at": datetime(2026, 1, 1)},
        {"run_id": ""},
    ],
)
def test_malformed_approval_rejected(changes):
    with pytest.raises(ValidationError):
        approval(**changes)


def test_accounting_is_exact_under_low_decimal_precision():
    ledger = BudgetLedger(approval(budget_inr=Decimal("1.000001")), lambda: NOW)
    with localcontext() as context:
        context.prec = 2
        ticket = ledger.reserve("synthetic.run", "openai", Decimal("1.000001"), Decimal(2))
        ledger.settle(ticket)
        assert ledger.committed_inr == Decimal("1.000001")
        with pytest.raises(ProviderError):
            ledger.reserve("synthetic.run", "openai", Decimal("0.000001"), Decimal(2))


@pytest.mark.parametrize("bound", [Decimal("0.0000001"), Decimal("1E+50")])
def test_unrepresentable_costs_denied(bound):
    adapter = SyntheticAdapter()
    with pytest.raises(ProviderError):
        asyncio.run(
            factory(adapter, ledger=BudgetLedger(approval(), lambda: NOW), bound=bound).analyze(
                TEXT
            )
        )
    assert adapter.calls == 0


def test_paid_embeddings_use_the_same_shared_gate():
    adapter = SyntheticAdapter()
    settings = paid_settings(embedding_provider="openai")
    with pytest.raises(ProviderError):
        asyncio.run(factory(adapter, settings=settings).embed(TEXT))
    ledger = BudgetLedger(approval(), lambda: NOW)
    assert asyncio.run(
        factory(adapter, settings=settings, ledger=ledger).embed(TEXT)
    ).provenance.synthetic
    assert adapter.calls == 1 and ledger.committed_inr == 1


@pytest.mark.parametrize("mutation", ["provider", "timestamp", "payload"])
def test_returned_objects_are_revalidated(mutation):
    class InvalidAdapter(SyntheticAdapter):
        async def analyze(self, query):
            result = await super().analyze(query)
            if mutation == "provider":
                return result.model_copy(
                    update={
                        "provider": self.identity.model_copy(update={"provider_id": "different"})
                    }
                )
            if mutation == "timestamp":
                return result.model_copy(
                    update={
                        "provenance": result.provenance.model_copy(
                            update={"observed_at": NOW + timedelta(seconds=1)}
                        )
                    }
                )
            return {"raw_sensitive_response": SECRET}

    adapter = InvalidAdapter()
    with pytest.raises(ProviderError, match="malformed_response") as caught:
        asyncio.run(factory(adapter, ledger=BudgetLedger(approval(), lambda: NOW)).analyze(TEXT))
    assert caught.value.__context__ is None


def test_factory_rejects_bypassed_settings_without_secret_context():
    invalid = paid_settings().model_copy(update={"llm_provider": SECRET})
    with pytest.raises(ConfigurationError) as caught:
        factory(SyntheticAdapter(), settings=invalid)
    assert SECRET not in str(caught.value) and caught.value.__context__ is None
