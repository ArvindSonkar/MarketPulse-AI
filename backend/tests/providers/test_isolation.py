"""Direct-call, alternate-factory and concurrent paid dispatch isolation."""

import asyncio
from decimal import Decimal

import pytest

from marketpulse_api.config import Settings
from marketpulse_api.providers.budget import BudgetLedger
from marketpulse_api.providers.contracts import Capability
from marketpulse_api.providers.factory import Binding, ProviderFactory
from marketpulse_api.providers.paid_gate import PaidGate
from marketpulse_api.providers.paid_openai import CONTEXT, IDENTITY, MODEL, OpenAIAdapter
from marketpulse_api.providers.registry import CapabilityRegistry, ProviderError


@pytest.mark.parametrize(
    "change", ["expired", "scope", "capability", "budget", "run", "flags", "credentials"]
)
def test_direct_adapter_denials_zero_calls(paid, change):
    approval = paid.approval
    settings = paid.settings
    run = "synthetic.run"
    if change == "expired":
        approval = approval.model_copy(update={"expires_at": paid.now})
    if change == "scope":
        approval = approval.model_copy(update={"provider_ids": frozenset({"groww"})})
    if change == "capability":
        approval = approval.model_copy(update={"capabilities": frozenset({Capability.MARKET})})
    if change == "budget":
        approval = approval.model_copy(update={"budget_inr": Decimal("0.001")})
    if change == "run":
        run = "wrong"
    if change == "flags":
        settings = Settings()
    if change == "credentials":
        settings = settings.model_copy(update={"openai_api_key": None})
    gate = PaidGate(settings, BudgetLedger(approval, lambda: paid.now), run, lambda: paid.now)
    adapter = OpenAIAdapter(gate, paid.sender, model=MODEL, pricing=paid.pricing)
    with pytest.raises(ProviderError):
        asyncio.run(adapter.analyze(paid.query))
    assert not paid.calls


def test_factory_same_gate_no_double_reservation(paid):
    factory = ProviderFactory(
        paid.settings,
        CapabilityRegistry([IDENTITY]),
        {"openai": Binding(analysis=paid.adapter)},
        ledger=paid.ledger,
        run_id="synthetic.run",
    )
    asyncio.run(factory.analyze(paid.query))
    assert len(paid.calls) == 1 and paid.ledger.committed_inr == paid.pricing.estimate(100, 20)


def test_alternative_factory_denied(paid):
    factory = ProviderFactory(
        paid.settings, CapabilityRegistry([IDENTITY]), {"openai": Binding(analysis=paid.adapter)}
    )
    with pytest.raises(ProviderError):
        asyncio.run(factory.analyze(paid.query))
    assert not paid.calls


@pytest.mark.parametrize("status", [400, 401, 403, 404, 429, 500])
def test_paid_errors_never_retry(paid, status):
    paid.status = status
    with pytest.raises(ProviderError):
        asyncio.run(paid.adapter.analyze(paid.query))
    assert len(paid.calls) == 1
    assert paid.ledger.committed_inr == paid.pricing.estimate(CONTEXT, 512)


@pytest.mark.parametrize(
    "error",
    [
        TimeoutError("SYNTHETIC_SECRET"),
        ConnectionError("SYNTHETIC_SECRET"),
        RuntimeError("SYNTHETIC_SECRET"),
    ],
)
def test_ambiguous_failure_keeps_bound_and_redacts(paid, error, caplog):
    paid.error = error
    with pytest.raises(ProviderError) as caught:
        asyncio.run(paid.adapter.analyze(paid.query))
    assert len(paid.calls) == 1 and paid.ledger.committed_inr == paid.pricing.estimate(CONTEXT, 512)
    assert caught.value.__context__ is None
    assert "SYNTHETIC_SECRET" not in str(caught.value) + caplog.text


def test_concurrent_reservation_and_cancel(paid):
    async def run():
        entered = asyncio.Event()
        closed = []

        async def sender(operation, body, credential):
            paid.calls.append(operation)
            entered.set()
            try:
                await asyncio.Future()
            finally:
                closed.append(True)

        bound = paid.pricing.estimate(CONTEXT, 512)
        ledger = BudgetLedger(
            paid.approval.model_copy(update={"budget_inr": bound}), lambda: paid.now
        )
        gate = PaidGate(paid.settings, ledger, "synthetic.run", lambda: paid.now)
        adapter = OpenAIAdapter(gate, sender, model=MODEL, pricing=paid.pricing)
        task = asyncio.create_task(adapter.analyze(paid.query))
        await entered.wait()
        with pytest.raises(ProviderError):
            await adapter.analyze(paid.query)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert len(paid.calls) == 1 and closed == [True] and ledger.committed_inr == bound

    asyncio.run(run())


def test_free_selection_never_uses_paid_binding(paid):
    factory = ProviderFactory(
        Settings(), CapabilityRegistry([IDENTITY]), {"openai": Binding(analysis=paid.adapter)}
    )
    with pytest.raises(ProviderError):
        asyncio.run(factory.analyze(paid.query))
    assert not paid.calls


def test_gate_operation_allowlist(paid):
    async def run():
        with pytest.raises(ProviderError):
            await paid.gate.execute(
                "groww",
                Capability.MARKET,
                paid.query,
                Decimal(1),
                paid.sender,
                "groww.order",
                {},
                lambda raw: (None, None),
            )

    asyncio.run(run())
    assert not paid.calls


def test_direct_http_denied_without_reservation(paid):
    import httpx2

    from marketpulse_api.providers.paid_http import PaidHttpSender

    async def run():
        calls = []

        async def handle(request):
            calls.append(request)
            return httpx2.Response(200, content=b"{}")

        sender = PaidHttpSender(transport=httpx2.MockTransport(handle))
        try:
            with pytest.raises(ProviderError):
                await sender("openai.responses", {}, paid.settings.openai_api_key)
            assert not calls
        finally:
            await sender.aclose()

    asyncio.run(run())


def test_real_http_boundary_mocked_single_use_and_redaction(paid, caplog):
    import logging

    import httpx2

    from marketpulse_api.providers.paid_http import PaidHttpSender

    async def run():
        calls = []

        async def handle(request):
            calls.append(request)
            assert str(request.url) == "https://api.openai.com/v1/responses"
            return httpx2.Response(200, json=paid.payload)

        sender = PaidHttpSender(transport=httpx2.MockTransport(handle))

        async def duplicate(operation, body, credential):
            result = await sender(operation, body, credential)
            with pytest.raises(ProviderError):
                await sender(operation, body, credential)
            return result

        try:
            adapter = OpenAIAdapter(
                paid.gate, duplicate, model=MODEL, pricing=paid.pricing, synthetic=True
            )
            assert (await adapter.analyze(paid.query)).provenance.synthetic
            assert len(calls) == 1
        finally:
            await sender.aclose()

    with caplog.at_level(logging.DEBUG):
        asyncio.run(run())
    assert paid.secret not in caplog.text and paid.query.text not in caplog.text


def test_groww_http_allowlist_and_no_order_surface(paid):
    import httpx2

    from marketpulse_api.providers.paid_groww import GrowwAdapter
    from marketpulse_api.providers.paid_http import PaidHttpSender

    async def run():
        sender = PaidHttpSender(transport=httpx2.MockTransport(lambda r: httpx2.Response(200)))
        try:
            for name in ("place_order", "modify_order", "cancel_order", "transfer", "withdraw"):
                assert not hasattr(sender, name) and not hasattr(GrowwAdapter, name)
            with pytest.raises(ProviderError):
                await sender("groww.order", {}, paid.settings.groww_access_token)
        finally:
            await sender.aclose()

    asyncio.run(run())


@pytest.mark.parametrize("mode", ["timeout", "cancel", "oversize", "redirect", "compressed"])
def test_http_stream_limits_cleanup_and_no_retry(paid, mode):
    import httpx2

    from marketpulse_api.providers.paid_http import PaidHttpSender

    async def run():
        entered = asyncio.Event()
        closed = []
        calls = []

        class Stream(httpx2.AsyncByteStream):
            async def __aiter__(self):
                entered.set()
                if mode in {"timeout", "cancel"}:
                    await asyncio.Future()
                yield b"x" * (1048577 if mode == "oversize" else 1)

            async def aclose(self):
                closed.append(True)

        async def handle(request):
            calls.append(request)
            return httpx2.Response(
                302 if mode == "redirect" else 200,
                headers={"content-encoding": "gzip"} if mode == "compressed" else {},
                stream=Stream(),
            )

        sender = PaidHttpSender(transport=httpx2.MockTransport(handle))
        gate = PaidGate(
            paid.settings, paid.ledger, "synthetic.run", lambda: paid.now, timeout_seconds=0.05
        )
        adapter = OpenAIAdapter(gate, sender, model=MODEL, pricing=paid.pricing)
        try:
            if mode == "cancel":
                task = asyncio.create_task(adapter.analyze(paid.query))
                await entered.wait()
                task.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await task
            else:
                with pytest.raises(ProviderError):
                    await adapter.analyze(paid.query)
            assert len(calls) == 1 and closed == [True]
            assert paid.ledger.committed_inr == paid.pricing.estimate(CONTEXT, 512)
        finally:
            await sender.aclose()

    asyncio.run(run())
