"""Disabled-by-default compact daily Alpha Vantage adapter, never premium endpoints."""

import hashlib
import json
from collections.abc import Callable, Mapping
from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, Field, SecretStr, field_validator

from marketpulse_api.providers.contracts import (
    Capability,
    Contract,
    Envelope,
    Finite,
    Identifier,
    Identity,
    MarketData,
    MarketQuery,
    Provenance,
    Value,
)
from marketpulse_api.providers.free_transport import FreeTransport
from marketpulse_api.providers.registry import ErrorCode, ProviderError

IDENTITY = Identity(provider_id="free", version="1", capabilities={Capability.MARKET})


class Instrument(Contract):
    symbol: Identifier
    exchange: Identifier
    currency: Identifier


class DailyBar(BaseModel):
    close: Annotated[Finite, Field(ge=0)] = Field(alias="4. close")
    volume: int = Field(alias="5. volume", ge=0)

    @field_validator("close", "volume", mode="before")
    @classmethod
    def no_boolean(cls, value: object) -> object:
        if isinstance(value, bool):
            raise ValueError("Boolean is not market data")
        return value


class DailySeries(BaseModel):
    series: dict[date, DailyBar] = Field(alias="Time Series (Daily)", max_length=100)


class FreeMarketAdapter:
    def __init__(
        self,
        transport: FreeTransport,
        clock: Callable[[], datetime],
        *,
        instruments: Mapping[str, Instrument],
        api_key: SecretStr | None = None,
        permission_reference: str | None = None,
        synthetic: bool = False,
    ) -> None:
        self._transport, self._clock = transport, clock
        self._instruments = dict(instruments)
        self._key, self._permission, self._synthetic = api_key, permission_reference, synthetic

    async def market_data(self, query: MarketQuery) -> Envelope:
        if not self._permission or self._key is None or not self._key.get_secret_value().strip():
            raise ProviderError(ErrorCode.PERMISSION)
        instrument = self._instruments.get(query.instrument_id)
        if instrument is None:
            raise ProviderError(ErrorCode.UNSUPPORTED)
        raw = await self._transport.request(
            "alphavantage.daily",
            {
                "function": "TIME_SERIES_DAILY",
                "outputsize": "compact",
                "datatype": "json",
                "symbol": instrument.symbol,
                "apikey": self._key.get_secret_value(),
            },
            query.request_id,
        )
        result = None
        code = ErrorCode.MALFORMED
        try:
            payload = json.loads(raw)
            if isinstance(payload, dict) and ("Note" in payload or "Information" in payload):
                code = ErrorCode.RATE_LIMITED
            else:
                parsed = DailySeries.model_validate(payload)
                eligible = [day for day in parsed.series if day < query.as_of.date()]
                if not eligible:
                    code = ErrorCode.UNAVAILABLE
                else:
                    day = max(eligible)
                    bar = parsed.series[day]
                    now = self._clock()
                    result = Envelope(
                        provider=IDENTITY,
                        capability=Capability.MARKET,
                        provenance=Provenance(
                            source_id="alphavantage",
                            record_id=query.instrument_id,
                            revision=hashlib.sha256(raw).hexdigest(),
                            synthetic=self._synthetic,
                            event_time=None,
                            observed_at=now,
                            retrieved_at=now,
                        ),
                        data=MarketData(
                            instrument_id=query.instrument_id,
                            currency=instrument.currency,
                            exchange=instrument.exchange,
                            source_symbol=instrument.symbol,
                            session_date=day,
                            price_basis="unadjusted",
                            frequency="daily",
                            price=Value(status="present", value=bar.close),
                            volume=Value(status="present", value=bar.volume),
                        ),
                    )
        except (ValueError, TypeError):
            pass
        if result is None:
            raise ProviderError(code)
        return result
