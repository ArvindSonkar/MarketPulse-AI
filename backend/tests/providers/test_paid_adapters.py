"""Offline normalization, request bounds and cost accounting acceptance."""

import asyncio
from datetime import timedelta
from decimal import Decimal, localcontext

import pytest
from pydantic import ValidationError

from marketpulse_api.providers.contracts import MarketQuery
from marketpulse_api.providers.paid_groww import Entitlement, GrowwAdapter, GrowwInstrument
from marketpulse_api.providers.paid_openai import CONTEXT, MODEL, OpenAIAdapter, Pricing
from marketpulse_api.providers.registry import ProviderError


def test_openai_normalization_usage_and_request(paid):
    result = asyncio.run(paid.adapter.analyze(paid.query))
    assert result.provenance.synthetic and result.data.model_version == MODEL
    assert result.data.input_tokens == 100 and result.data.output_tokens == 20
    assert paid.ledger.committed_inr == paid.pricing.estimate(100, 20)
    operation, body = paid.calls[0]
    assert operation == "openai.responses"
    assert body["store"] is False and body["tools"] == [] and body["stream"] is False
    assert body["text"]["format"]["strict"] is True


@pytest.mark.parametrize(
    "mutation", ["status", "model", "summary", "refusal", "usage", "tokens", "tool"]
)
def test_bad_openai_response_keeps_reservation(paid, mutation):
    if mutation == "status":
        paid.payload["status"] = "incomplete"
    if mutation == "model":
        paid.payload["model"] = "different"
    if mutation == "summary":
        paid.payload["output"][0]["content"][0]["text"] = '{"wrong":1}'
    if mutation == "refusal":
        paid.payload["output"][0]["content"][0]["type"] = "refusal"
    if mutation == "usage":
        paid.payload["usage"]["total_tokens"] = 0
    if mutation == "tokens":
        paid.payload["usage"] = {"input_tokens": 100, "output_tokens": 513, "total_tokens": 613}
    if mutation == "tool":
        paid.payload["output"][0]["type"] = "function_call"
    with pytest.raises(ProviderError, match="malformed_response"):
        asyncio.run(paid.adapter.analyze(paid.query))
    assert paid.ledger.committed_inr == paid.pricing.estimate(CONTEXT, 512)


def test_missing_usage_retains_bound(paid):
    paid.payload.pop("usage")
    result = asyncio.run(paid.adapter.analyze(paid.query))
    assert result.data.input_tokens is None and result.data.usage_estimate_inr is None
    assert paid.ledger.committed_inr == paid.pricing.estimate(CONTEXT, 512)


@pytest.mark.parametrize("limit", [0, -1, 32769, True])
def test_output_bounds_before_transport(paid, limit):
    adapter = OpenAIAdapter(
        paid.gate, paid.sender, model=MODEL, pricing=paid.pricing, max_output_tokens=limit
    )
    with pytest.raises(ProviderError):
        asyncio.run(adapter.analyze(paid.query))
    assert not paid.calls


def test_input_bound(paid):
    with pytest.raises(ProviderError):
        asyncio.run(paid.adapter.analyze(paid.query.model_copy(update={"text": "x" * 16385})))
    assert not paid.calls


@pytest.mark.parametrize("model,pricing", [("unknown", True), (MODEL, False)])
def test_unknown_model_or_pricing(paid, model, pricing):
    adapter = OpenAIAdapter(
        paid.gate, paid.sender, model=model, pricing=paid.pricing if pricing else None
    )
    with pytest.raises(ProviderError):
        asyncio.run(adapter.analyze(paid.query))
    assert not paid.calls


def test_versioned_pricing_and_exact_rounding(paid):
    with pytest.raises(ValidationError):
        Pricing(version="unknown", model=MODEL, inr_micro_per_usd=100000000, expires_at=paid.now)
    with localcontext() as ctx:
        ctx.prec = 2
        assert paid.pricing.estimate(100, 20) == Decimal("0.007200")


def test_expired_pricing(paid):
    pricing = paid.pricing.model_copy(update={"expires_at": paid.now})
    with pytest.raises(ProviderError):
        asyncio.run(
            OpenAIAdapter(paid.gate, paid.sender, model=MODEL, pricing=pricing).analyze(paid.query)
        )
    assert not paid.calls


def groww(paid, **changes):
    values = dict(
        permission_reference="synthetic.permission",
        billing_reference="synthetic.invoice",
        token_expires_at=paid.now + timedelta(minutes=30),
        entitlement_expires_at=paid.now + timedelta(hours=1),
        subscription_reserve_inr=Decimal(5),
    )
    values.update(changes)
    return GrowwAdapter(
        paid.gate,
        paid.sender,
        instruments={"SYNTHETIC": GrowwInstrument(exchange="NSE", symbol="SYNTHETIC")},
        entitlement=Entitlement(**values),
        synthetic=True,
    )


def test_groww_quote_only_zero_values(paid):
    paid.payload = {
        "status": "SUCCESS",
        "payload": {
            "last_price": 0.0,
            "volume": 0,
            "last_trade_time": int(paid.now.timestamp()) * 1000,
        },
    }
    result = asyncio.run(
        groww(paid).market_data(
            MarketQuery(request_id="s", as_of=paid.now, instrument_id="SYNTHETIC")
        )
    )
    assert result.data.price.value == result.data.volume.value == 0
    assert result.data.exchange == "NSE" and result.data.currency == "INR"
    assert result.provenance.event_time == paid.now and result.provenance.synthetic
    assert paid.calls[0][0] == "groww.quote" and paid.calls[0][1]["segment"] == "CASH"
    assert paid.ledger.committed_inr == 5


@pytest.mark.parametrize("field", ["token_expires_at", "entitlement_expires_at"])
def test_expired_groww_credentials_or_entitlement(paid, field):
    with pytest.raises(ProviderError):
        asyncio.run(
            groww(paid, **{field: paid.now}).market_data(
                MarketQuery(request_id="s", as_of=paid.now, instrument_id="SYNTHETIC")
            )
        )
    assert not paid.calls


@pytest.mark.parametrize(
    "payload",
    [
        {"status": "FAILURE"},
        {"status": "SUCCESS", "payload": {"last_price": -1}},
        {"status": "SUCCESS", "payload": {"last_price": float("nan")}},
        {"status": "SUCCESS", "payload": {"last_price": 1, "volume": -1}},
    ],
)
def test_malformed_groww(paid, payload):
    paid.payload = payload
    with pytest.raises(ProviderError, match="malformed_response"):
        asyncio.run(
            groww(paid).market_data(
                MarketQuery(request_id="s", as_of=paid.now, instrument_id="SYNTHETIC")
            )
        )
    assert paid.ledger.committed_inr == 5


def test_groww_missing_entitlement_and_unsupported_symbol(paid):
    adapter = GrowwAdapter(paid.gate, paid.sender, instruments={})
    query = MarketQuery(request_id="s", as_of=paid.now, instrument_id="UNKNOWN")
    with pytest.raises(ProviderError):
        asyncio.run(adapter.market_data(query))
    with pytest.raises(ProviderError, match="unsupported_capability"):
        asyncio.run(groww(paid).market_data(query))
    assert not paid.calls


def test_groww_concrete_http_quote_and_throttle(paid):
    import httpx2

    from marketpulse_api.providers.paid_http import PaidHttpSender

    async def run():
        calls = []

        async def handle(request):
            calls.append(request)
            assert request.method == "GET"
            assert request.url.host == "api.groww.in"
            assert request.url.path == "/v1/live-data/quote"
            assert dict(request.url.params) == {
                "exchange": "NSE",
                "segment": "CASH",
                "trading_symbol": "SYNTHETIC",
            }
            assert request.headers["X-API-VERSION"] == "1.0"
            return httpx2.Response(200, json={"status": "SUCCESS", "payload": {"last_price": 1}})

        sender = PaidHttpSender(transport=httpx2.MockTransport(handle))
        paid.sender = sender
        adapter = groww(paid)
        query = MarketQuery(request_id="s", as_of=paid.now, instrument_id="SYNTHETIC")
        try:
            result = await adapter.market_data(query)
            assert result.data.frequency == "unknown" and result.provenance.event_time is None
            with pytest.raises(ProviderError, match="rate_limited"):
                await adapter.market_data(query)
            assert len(calls) == 1
        finally:
            await sender.aclose()

    asyncio.run(run())


def test_point_in_time_and_future_trade_rejected(paid):
    with pytest.raises(ProviderError, match="malformed_response"):
        asyncio.run(
            paid.adapter.analyze(
                paid.query.model_copy(update={"as_of": paid.now - timedelta(seconds=1)})
            )
        )
    paid.payload = {
        "status": "SUCCESS",
        "payload": {"last_price": 1, "last_trade_time": int(paid.now.timestamp() + 1) * 1000},
    }
    with pytest.raises(ProviderError, match="malformed_response"):
        asyncio.run(
            groww(paid).market_data(
                MarketQuery(request_id="s", as_of=paid.now, instrument_id="SYNTHETIC")
            )
        )
