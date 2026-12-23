"""Metadata-only GDELT/RSS adapters. Publisher permission is explicit, never inferred."""

import hashlib
import json
from collections.abc import Callable
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from pydantic import BaseModel, ConfigDict, Field

from marketpulse_api.providers.contracts import (
    Capability,
    Envelope,
    Identity,
    News,
    NewsQuery,
    Provenance,
    Value,
)
from marketpulse_api.providers.free_transport import FreeTransport
from marketpulse_api.providers.registry import ErrorCode, ProviderError

IDENTITY = Identity(provider_id="gdelt_rss", version="1", capabilities={Capability.NEWS})


def web_url(value: str) -> str:
    parts = urlsplit(value)
    if (
        len(value) > 4096
        or parts.scheme not in {"https", "http"}
        or not parts.hostname
        or parts.username
        or parts.password
        or any(ord(c) < 33 for c in value)
    ):
        raise ValueError("Invalid source URL")
    return value


def news_record(
    source: str,
    title: str,
    url: str,
    stamp: datetime | None,
    retrieved: datetime,
    *,
    synthetic: bool,
    language: str | None = None,
) -> Envelope:
    url = web_url(url)
    digest = hashlib.sha256(url.encode()).hexdigest()
    revision = hashlib.sha256(json.dumps([title, url, str(stamp), language]).encode()).hexdigest()
    return Envelope(
        provider=IDENTITY,
        capability=Capability.NEWS,
        provenance=Provenance(
            source_id=source,
            record_id=digest,
            revision=revision,
            synthetic=synthetic,
            event_time=stamp,
            observed_at=retrieved,
            retrieved_at=retrieved,
        ),
        data=News(
            headline=title,
            text=Value(status="unsupported"),
            source_url=url,
            language=language,
            source_domain=urlsplit(url).hostname,
        ),
    )


class Article(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, hide_input_in_errors=True)
    title: str = Field(min_length=1, max_length=4096)
    url: str
    seendate: str | None = None
    language: str | None = None


class ArticleList(BaseModel):
    articles: list[Article] = Field(max_length=250)


class GdeltAdapter:
    def __init__(
        self,
        transport: FreeTransport,
        clock: Callable[[], datetime],
        *,
        enabled: bool = False,
        synthetic: bool = False,
    ) -> None:
        self._transport, self._clock = transport, clock
        self._enabled, self._synthetic = enabled, synthetic

    async def collect(self, query: NewsQuery) -> tuple[Envelope, ...]:
        if not self._enabled:
            raise ProviderError(ErrorCode.PERMISSION)
        raw = await self._transport.request(
            "gdelt.articles",
            {
                "query": query.topic,
                "mode": "artlist",
                "format": "json",
                "maxrecords": 250,
            },
            query.request_id,
        )
        records = None
        try:
            parsed = ArticleList.model_validate_json(raw)
            now = self._clock()
            unique: dict[str, Envelope] = {}
            for article in parsed.articles:
                stamp = (
                    datetime.strptime(article.seendate, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
                    if article.seendate
                    else None
                )
                unique.setdefault(
                    article.url,
                    news_record(
                        "gdelt",
                        article.title,
                        article.url,
                        stamp,
                        now,
                        synthetic=self._synthetic,
                        language=article.language,
                    ),
                )
            records = tuple(unique.values())
        except (ValueError, TypeError):
            pass
        if records is None:
            raise ProviderError(ErrorCode.MALFORMED)
        return records

    async def news(self, query: NewsQuery) -> Envelope:
        records = await self.collect(query)
        if not records:
            raise ProviderError(ErrorCode.UNAVAILABLE)
        return records[0]


class NoDoctype(ET.TreeBuilder):
    def doctype(self, name: str, pubid: str | None, system: str | None) -> None:
        raise ValueError("DTD forbidden")


class RssAdapter:
    def __init__(
        self,
        transport: FreeTransport,
        clock: Callable[[], datetime],
        *,
        feed_url: str,
        permission_reference: str | None = None,
        synthetic: bool = False,
    ) -> None:
        self._transport, self._clock = transport, clock
        self._url = web_url(feed_url)
        self._permission, self._synthetic = permission_reference, synthetic

    async def collect(self, query: NewsQuery) -> tuple[Envelope, ...]:
        if not self._permission:
            raise ProviderError(ErrorCode.PERMISSION)
        raw = await self._transport.request("rss.feed", {"url": self._url}, query.request_id)
        records = None
        try:
            root = ET.fromstring(raw, parser=ET.XMLParser(target=NoDoctype()))
            nodes = list(root.iter())
            if len(nodes) > 5000:
                raise ValueError("Feed too large")
            if root.tag not in {"rss", "{http://www.w3.org/2005/Atom}feed"}:
                raise ValueError("Unsupported feed")
            unique: dict[str, Envelope] = {}
            now = self._clock()
            for node in nodes:
                if node.tag not in {"item", "{http://www.w3.org/2005/Atom}entry"}:
                    continue
                fields = {child.tag.rsplit("}", 1)[-1]: child for child in node}
                title = fields.get("title")
                link = fields.get("link")
                if title is None or link is None or not title.text:
                    raise ValueError("Missing metadata")
                url = link.get("href") or link.text
                if not url:
                    raise ValueError("Missing link")
                date = fields.get("pubDate")
                if date is None:
                    date = fields.get("published")
                stamp = None
                if date is not None and date.text:
                    stamp = (
                        parsedate_to_datetime(date.text)
                        if date.tag == "pubDate"
                        else datetime.fromisoformat(date.text.replace("Z", "+00:00"))
                    )
                    if stamp.utcoffset() is None:
                        raise ValueError("Timezone required")
                unique.setdefault(
                    url, news_record("rss", title.text, url, stamp, now, synthetic=self._synthetic)
                )
                if len(unique) > 250:
                    raise ValueError("Too many items")
            records = tuple(unique.values())
        except (ValueError, TypeError, ET.ParseError):
            pass
        if records is None:
            raise ProviderError(ErrorCode.MALFORMED)
        return records

    async def news(self, query: NewsQuery) -> Envelope:
        records = await self.collect(query)
        if not records:
            raise ProviderError(ErrorCode.UNAVAILABLE)
        return records[0]
