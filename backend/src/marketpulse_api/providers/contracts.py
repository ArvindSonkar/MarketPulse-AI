"""Immutable normalized contracts; timestamps describe knowledge, not just events."""

from datetime import date, datetime
from enum import StrEnum
from typing import Annotated, Literal, Protocol, Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

Identifier = Annotated[str, Field(min_length=1, max_length=128, pattern=r"^[a-zA-Z0-9_.:-]+$")]
Finite = Annotated[float, Field(allow_inf_nan=False)]


class Contract(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", hide_input_in_errors=True)


class Capability(StrEnum):
    MARKET = "market_data"
    NEWS = "news"
    ANALYSIS = "analysis"
    EMBEDDINGS = "embeddings"


class Identity(Contract):
    provider_id: Identifier
    version: Identifier
    capabilities: frozenset[Capability]


class Provenance(Contract):
    source_id: Identifier
    record_id: Identifier
    revision: Identifier
    synthetic: bool
    event_time: AwareDatetime | None
    observed_at: AwareDatetime
    retrieved_at: AwareDatetime

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.observed_at > self.retrieved_at:
            raise ValueError("Observation cannot follow retrieval")
        return self

    def available_as_of(self, cutoff: datetime) -> bool:
        if cutoff.utcoffset() is None:
            raise ValueError("Timezone required")
        return max(self.observed_at, self.retrieved_at) <= cutoff


class Value[T](Contract):
    status: Literal["present", "missing", "unavailable", "unsupported"]
    value: T | None = None

    @model_validator(mode="after")
    def consistent(self) -> Self:
        if (self.status == "present") != (self.value is not None):
            raise ValueError("Presence and value disagree")
        return self


class MarketData(Contract):
    kind: Literal["market_data"] = "market_data"
    instrument_id: Identifier
    currency: Identifier
    price: Value[Finite]
    volume: Value[Annotated[int, Field(strict=True, ge=0)]]
    exchange: Identifier | None = None
    source_symbol: Identifier | None = None
    session_date: date | None = None
    price_basis: Literal["unknown", "unadjusted", "adjusted"] = "unknown"
    frequency: Literal["unknown", "daily"] = "unknown"


class News(Contract):
    kind: Literal["news"] = "news"
    headline: Annotated[str, Field(min_length=1, max_length=4096)]
    text: Value[str]
    source_url: Annotated[str, Field(max_length=4096)] | None = None
    language: Annotated[str, Field(max_length=128)] | None = None
    source_domain: Annotated[str, Field(max_length=253)] | None = None


class Analysis(Contract):
    kind: Literal["analysis"] = "analysis"
    input_record_id: Identifier
    model_version: Identifier
    summary: Value[str]
    input_tokens: Annotated[int, Field(strict=True, ge=0)] | None = None
    output_tokens: Annotated[int, Field(strict=True, ge=0)] | None = None
    pricing_version: Identifier | None = None
    usage_estimate_inr: str | None = None


class Embeddings(Contract):
    kind: Literal["embeddings"] = "embeddings"
    input_record_id: Identifier
    model_version: Identifier
    dimensions: Annotated[int, Field(strict=True, gt=0, le=65536)]
    vector: Value[tuple[Finite, ...]]

    @model_validator(mode="after")
    def dimension_matches(self) -> Self:
        if self.vector.value is not None and len(self.vector.value) != self.dimensions:
            raise ValueError("Embedding dimensions disagree")
        return self


Payload = Annotated[MarketData | News | Analysis | Embeddings, Field(discriminator="kind")]


class Envelope(Contract):
    schema_version: Literal[1] = 1
    provider: Identity
    capability: Capability
    provenance: Provenance
    data: Payload

    @model_validator(mode="after")
    def supported(self) -> Self:
        if self.capability not in self.provider.capabilities or self.data.kind != self.capability:
            raise ValueError("Capability mismatch")
        return self


class Query(Contract):
    request_id: Identifier
    as_of: AwareDatetime


class MarketQuery(Query):
    instrument_id: Identifier


class NewsQuery(Query):
    topic: Annotated[str, Field(min_length=1, max_length=1024)]


class TextQuery(Query):
    input_record_id: Identifier
    text: Annotated[str, Field(min_length=1, max_length=100000)]


class MarketProvider(Protocol):
    async def market_data(self, query: MarketQuery) -> Envelope: ...


class NewsProvider(Protocol):
    async def news(self, query: NewsQuery) -> Envelope: ...


class AnalysisProvider(Protocol):
    async def analyze(self, query: TextQuery) -> Envelope: ...


class EmbeddingsProvider(Protocol):
    async def embed(self, query: TextQuery) -> Envelope: ...
