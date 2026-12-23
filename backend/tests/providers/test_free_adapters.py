"""Deterministic synthetic-only adapter and transport acceptance."""

import asyncio
import json
from datetime import UTC, datetime

import pytest
from pydantic import SecretStr

from marketpulse_api.providers.contracts import MarketQuery, NewsQuery, TextQuery
from marketpulse_api.providers.free_market import FreeMarketAdapter, Instrument
from marketpulse_api.providers.free_news import GdeltAdapter, RssAdapter
from marketpulse_api.providers.free_ollama import OllamaAdapter
from marketpulse_api.providers.free_transport import FreeTransport, Response, TransportPolicy
from marketpulse_api.providers.registry import ProviderError

NOW = datetime(2026, 1, 2, tzinfo=UTC)
NEWS = NewsQuery(request_id="synthetic.request", as_of=NOW, topic="Synthetic")
TEXT = TextQuery(
    request_id="synthetic.request",
    as_of=NOW,
    input_record_id="synthetic.input",
    text="Synthetic untrusted text",
)


class Sender:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []
        self.delays = []
        self.time = 0

    async def __call__(self, operation, parameters, max_bytes):
        self.calls.append((operation, parameters))
        result = self.responses.pop(0)
        if isinstance(result, Exception):
            raise result
        return result

    async def sleep(self, delay):
        self.delays.append(delay)
        self.time += delay

    def transport(self, **policy):
        return FreeTransport(
            self,
            TransportPolicy(**policy),
            sleep=self.sleep,
            monotonic=lambda: self.time,
            clock=lambda: NOW,
            jitter=lambda: 0,
        )


def response(value):
    return Response(200, json.dumps(value).encode())


def test_gdelt_normalization_deduplication_and_unknown_time():
    article = {
        "title": "Synthetic only",
        "url": "https://example.org/article",
        "language": "English",
    }
    sender = Sender(response({"articles": [article, article]}))
    records = asyncio.run(
        GdeltAdapter(sender.transport(), lambda: NOW, enabled=True, synthetic=True).collect(NEWS)
    )
    assert len(records) == 1
    assert records[0].provenance.synthetic
    assert records[0].provenance.event_time is None
    assert records[0].data.source_url == article["url"]
    assert records[0].data.text.status == "unsupported"


@pytest.mark.parametrize(
    "body",
    [
        b"broken",
        b"{}",
        b'{"articles":[{}]}',
        b'{"articles":[{"title":"Synthetic","url":"file:///private"}]}',
    ],
)
def test_gdelt_malformed_redacted(body):
    with pytest.raises(ProviderError, match="malformed_response") as caught:
        asyncio.run(
            GdeltAdapter(
                Sender(Response(200, body)).transport(), lambda: NOW, enabled=True, synthetic=True
            ).collect(NEWS)
        )
    assert caught.value.__context__ is None


@pytest.mark.parametrize(
    "xml",
    [
        b"<rss><channel><item><title>Synthetic</title><link>https://example.org/a</link></item></channel></rss>",
        b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Synthetic</title><link href="https://example.org/a"/></entry></feed>',
    ],
)
def test_rss_atom_metadata(xml):
    adapter = RssAdapter(
        Sender(Response(200, xml)).transport(),
        lambda: NOW,
        feed_url="https://example.org/feed",
        permission_reference="synthetic.permission",
        synthetic=True,
    )
    result = asyncio.run(adapter.news(NEWS))
    assert result.provenance.synthetic and result.data.source_url == "https://example.org/a"


@pytest.mark.parametrize(
    "xml",
    [
        b"broken",
        b"<rss><item/></rss>",
        b'<!DOCTYPE rss [<!ENTITY x SYSTEM "file:///private">]><rss>&x;</rss>',
        '<!DOCTYPE rss [<!ENTITY x "expanded">]><rss>&x;</rss>'.encode("utf-16"),
        b"<rss><item><title>Synthetic</title><link>file:///private</link></item></rss>",
    ],
)
def test_unsafe_xml_rejected(xml):
    adapter = RssAdapter(
        Sender(Response(200, xml)).transport(),
        lambda: NOW,
        feed_url="https://example.org/feed",
        permission_reference="synthetic.permission",
        synthetic=True,
    )
    with pytest.raises(ProviderError, match="malformed_response"):
        asyncio.run(adapter.collect(NEWS))


def test_permissions_prevent_dispatch():
    sender = Sender()
    adapters = [
        GdeltAdapter(sender.transport(), lambda: NOW),
        RssAdapter(sender.transport(), lambda: NOW, feed_url="https://example.org/feed"),
    ]
    for adapter in adapters:
        with pytest.raises(ProviderError, match="permission_denied"):
            asyncio.run(adapter.news(NEWS))
    assert not sender.calls


def test_market_zero_daily_unadjusted_provenance():
    sender = Sender(
        response({"Time Series (Daily)": {"2026-01-01": {"4. close": "0", "5. volume": "0"}}})
    )
    adapter = FreeMarketAdapter(
        sender.transport(),
        lambda: NOW,
        instruments={"SYNTHETIC": Instrument(symbol="SYNTHETIC", exchange="TEST", currency="INR")},
        api_key=SecretStr("SYNTHETIC_ONLY"),
        permission_reference="synthetic.permission",
        synthetic=True,
    )
    result = asyncio.run(
        adapter.market_data(MarketQuery(request_id="s", as_of=NOW, instrument_id="SYNTHETIC"))
    )
    assert result.data.price.value == result.data.volume.value == 0
    assert result.data.price_basis == "unadjusted" and result.data.frequency == "daily"
    assert result.provenance.event_time is None and result.provenance.synthetic
    assert sender.calls[0][1]["outputsize"] == "compact"


@pytest.mark.parametrize(
    "status,category,count",
    [
        (429, "rate_limited", 2),
        (503, "unavailable", 2),
        (401, "authentication", 1),
        (403, "permission_denied", 1),
        (404, "unavailable", 1),
        (400, "malformed_response", 1),
    ],
)
def test_status_retry_policy(status, category, count):
    sender = Sender(Response(status, b"SYNTHETIC_SECRET"), Response(status, b"SYNTHETIC_SECRET"))
    with pytest.raises(ProviderError, match=category) as caught:
        asyncio.run(sender.transport().request("test", {}, "synthetic"))
    assert len(sender.calls) == count and caught.value.__context__ is None


@pytest.mark.parametrize(
    "error,category",
    [
        (TimeoutError("SECRET"), "timeout"),
        (ConnectionError("SECRET"), "unavailable"),
        (RuntimeError("SECRET"), "internal_error"),
    ],
)
def test_network_errors_redacted(error, category):
    sender = Sender(error, error)
    with pytest.raises(ProviderError, match=category) as caught:
        asyncio.run(sender.transport().request("test", {}, "synthetic"))
    assert caught.value.__context__ is None and "SECRET" not in str(caught.value)


def test_retry_after_and_response_bound():
    sender = Sender(Response(429, b"", "20"), Response(200, b"ok"))
    assert asyncio.run(sender.transport().request("test", {}, "synthetic")) == b"ok"
    assert max(sender.delays) >= 20
    with pytest.raises(ProviderError, match="malformed_response"):
        asyncio.run(Sender(Response(200, b"123")).transport(max_bytes=2).request("test", {}, "s"))


def test_ollama_success_and_no_pull_or_fallback():
    sender = Sender(
        response({"model": "synthetic:1", "response": "Synthetic summary", "done": True}),
        response({"model": "synthetic:1", "embeddings": [[0.0, 1.0]]}),
    )
    adapter = OllamaAdapter(
        sender.transport(),
        lambda: NOW,
        model="synthetic:1",
        dimensions=2,
        local_model_verified=True,
        synthetic=True,
    )
    assert asyncio.run(adapter.analyze(TEXT)).provenance.synthetic
    assert asyncio.run(adapter.embed(TEXT)).data.vector.value == (0.0, 1.0)
    assert [call[0] for call in sender.calls] == ["ollama.generate", "ollama.embed"]
    assert sender.calls[1][1]["truncate"] is False


@pytest.mark.parametrize(
    "payload",
    [
        {"model": "wrong", "embeddings": [[0.0, 1.0]]},
        {"model": "synthetic:1", "embeddings": [[1.0]]},
        {"model": "synthetic:1", "embeddings": [[float("nan"), 1.0]]},
    ],
)
def test_invalid_embeddings(payload):
    adapter = OllamaAdapter(
        Sender(response(payload)).transport(),
        lambda: NOW,
        model="synthetic:1",
        dimensions=2,
        local_model_verified=True,
        synthetic=True,
    )
    with pytest.raises(ProviderError, match="malformed_response"):
        asyncio.run(adapter.embed(TEXT))


def test_missing_model_no_retry_download_or_substitution():
    sender = Sender(Response(404, b"model missing"))
    adapter = OllamaAdapter(
        sender.transport(),
        lambda: NOW,
        model="synthetic:1",
        dimensions=2,
        local_model_verified=True,
        synthetic=True,
    )
    with pytest.raises(ProviderError, match="unavailable"):
        asyncio.run(adapter.analyze(TEXT))
    assert len(sender.calls) == 1


def test_cancellation_releases_transport():
    async def run():
        entered = asyncio.Event()
        finished = []

        async def sender(operation, parameters, max_bytes):
            entered.set()
            try:
                await asyncio.Future()
            finally:
                finished.append(True)

        transport = FreeTransport(sender, TransportPolicy(min_interval_seconds=0))
        task = asyncio.create_task(transport.request("test", {}, "synthetic"))
        await entered.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert finished == [True] and not transport._lock.locked()

    asyncio.run(run())


@pytest.mark.parametrize("address", ["127.0.0.1", "10.0.0.1", "169.254.169.254", "::1"])
def test_http_blocks_private_dns(address):
    import httpx2

    from marketpulse_api.providers.free_http import HttpSender

    async def run():
        calls = []

        async def resolver(host):
            return (address,)

        async def handler(request):
            calls.append(request)
            return httpx2.Response(200, content=b"ok")

        sender = HttpSender(
            feed_urls=frozenset({"https://example.org/feed"}),
            resolver=resolver,
            transport=httpx2.MockTransport(handler),
        )
        try:
            with pytest.raises(ProviderError, match="permission_denied"):
                await sender("rss.feed", {"url": "https://example.org/feed"}, 100)
            assert not calls
        finally:
            await sender.aclose()

    asyncio.run(run())


def test_http_pins_public_dns_and_does_not_follow_redirect():
    import httpx2

    from marketpulse_api.providers.free_http import HttpSender

    async def run():
        calls = []

        async def resolver(host):
            return ("93.184.216.34",)

        async def handler(request):
            calls.append(request)
            assert request.url.host == "93.184.216.34"
            assert request.headers["host"] == "example.org"
            assert request.extensions["sni_hostname"] == "example.org"
            return httpx2.Response(302, headers={"location": "http://127.0.0.1/private"})

        sender = HttpSender(
            feed_urls=frozenset({"https://example.org/feed"}),
            resolver=resolver,
            transport=httpx2.MockTransport(handler),
        )
        try:
            with pytest.raises(ProviderError, match="malformed_response"):
                await FreeTransport(sender, TransportPolicy()).request(
                    "rss.feed", {"url": "https://example.org/feed"}, "s"
                )
            assert len(calls) == 1
        finally:
            await sender.aclose()

    asyncio.run(run())


@pytest.mark.parametrize(
    "url",
    [
        "file:///private",
        "http://example.org/feed",
        "https://user:secret@example.org/feed",
        "https://example.org:8000/feed",
    ],
)
def test_http_unsafe_feed_urls(url):
    from marketpulse_api.providers.free_http import HttpSender

    async def run():
        sender = HttpSender(feed_urls=frozenset({url}))
        try:
            with pytest.raises(ProviderError, match="permission_denied"):
                await sender("rss.feed", {"url": url}, 100)
        finally:
            await sender.aclose()

    asyncio.run(run())


def test_http_stream_limit_and_secret_logging(caplog):
    import logging

    import httpx2

    from marketpulse_api.providers.free_http import HttpSender

    async def run():
        async def resolver(host):
            return ("93.184.216.34",)

        async def handler(request):
            return httpx2.Response(200, content=b"oversized")

        sender = HttpSender(resolver=resolver, transport=httpx2.MockTransport(handler))
        try:
            with pytest.raises(ProviderError, match="malformed_response"):
                await sender("alphavantage.daily", {"apikey": "SYNTHETIC_SECRET"}, 2)
        finally:
            await sender.aclose()

    with caplog.at_level(logging.DEBUG):
        asyncio.run(run())
    assert "SYNTHETIC_SECRET" not in caplog.text


@pytest.mark.parametrize("value", ["NaN", "-1", True, "garbage"])
def test_market_invalid_values(value):
    sender = Sender(
        response({"Time Series (Daily)": {"2026-01-01": {"4. close": value, "5. volume": "0"}}})
    )
    adapter = FreeMarketAdapter(
        sender.transport(),
        lambda: NOW,
        instruments={"S": Instrument(symbol="S", exchange="TEST", currency="INR")},
        api_key=SecretStr("SYNTHETIC"),
        permission_reference="synthetic",
        synthetic=True,
    )
    with pytest.raises(ProviderError, match="malformed_response"):
        asyncio.run(adapter.market_data(MarketQuery(request_id="s", as_of=NOW, instrument_id="S")))


def test_factory_reuses_registry_and_preserves_temporal_guard():
    from marketpulse_api.config import Settings
    from marketpulse_api.providers.factory import Binding, ProviderFactory
    from marketpulse_api.providers.free_news import IDENTITY
    from marketpulse_api.providers.registry import CapabilityRegistry

    sender = Sender(
        response({"articles": [{"title": "Synthetic", "url": "https://example.org/a"}]})
    )
    adapter = GdeltAdapter(sender.transport(), lambda: NOW, enabled=True, synthetic=True)
    factory = ProviderFactory(
        Settings(), CapabilityRegistry([IDENTITY]), {"gdelt_rss": Binding(news=adapter)}
    )
    result = asyncio.run(factory.news(NEWS))
    assert result.provenance.available_as_of(NOW)
    assert not result.provenance.available_as_of(NOW.replace(year=2025))


def test_quota_counts_retries_and_never_resets_automatically():
    sender = Sender(Response(503, b""), Response(200, b"unused"))
    transport = sender.transport(request_limit=1)
    with pytest.raises(ProviderError, match="rate_limited"):
        asyncio.run(transport.request("test", {}, "s"))
    assert len(sender.calls) == 1
    with pytest.raises(ProviderError, match="rate_limited"):
        asyncio.run(transport.request("test", {}, "s"))
    assert len(sender.calls) == 1


def test_retry_after_date_and_excessive_delay():
    sender = Sender(Response(429, b"", "Fri, 02 Jan 2026 00:00:30 GMT"), Response(200, b"ok"))
    assert asyncio.run(sender.transport().request("test", {}, "s")) == b"ok"
    assert max(sender.delays) >= 30
    sender = Sender(Response(429, b"", "3600"))
    with pytest.raises(ProviderError, match="rate_limited"):
        asyncio.run(sender.transport().request("test", {}, "s"))
    assert len(sender.calls) == 1


def test_actual_timeout_and_no_generation_retry():
    async def run():
        calls = []

        async def sender(operation, parameters, max_bytes):
            calls.append(operation)
            await asyncio.Future()

        transport = FreeTransport(sender, TransportPolicy(timeout_seconds=0.001))
        with pytest.raises(ProviderError, match="timeout"):
            await transport.request("ollama.generate", {}, "s", retry_safe=False)
        assert calls == ["ollama.generate"]

    asyncio.run(run())


def test_empty_news_and_unsupported_market():
    adapter = GdeltAdapter(
        Sender(response({"articles": []})).transport(), lambda: NOW, enabled=True, synthetic=True
    )
    with pytest.raises(ProviderError, match="unavailable"):
        asyncio.run(adapter.news(NEWS))
    sender = Sender()
    adapter = FreeMarketAdapter(
        sender.transport(),
        lambda: NOW,
        instruments={},
        api_key=SecretStr("SYNTHETIC"),
        permission_reference="synthetic",
    )
    with pytest.raises(ProviderError, match="unsupported_capability"):
        asyncio.run(adapter.market_data(MarketQuery(request_id="s", as_of=NOW, instrument_id="S")))
    assert not sender.calls
