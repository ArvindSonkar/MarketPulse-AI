"""Optional CASH quote only; no order/account/token-issuance endpoints."""

import hashlib
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from marketpulse_api.providers.budget import Money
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
from marketpulse_api.providers.paid_gate import GuardedAdapter, PaidGate, PaidSender
from marketpulse_api.providers.registry import ErrorCode, ProviderError

IDENTITY = Identity(provider_id="groww", version="1", capabilities={Capability.MARKET})


class GrowwInstrument(Contract):
    exchange: Literal["NSE", "BSE"]
    symbol: Identifier


class Entitlement(Contract):
    permission_reference: Identifier
    billing_reference: Identifier
    token_expires_at: AwareDatetime
    entitlement_expires_at: AwareDatetime
    # Explicit approved allocation, NOT a claimed per-request price.
    subscription_reserve_inr: Money


class Quote(BaseModel):
    model_config = ConfigDict(strict=True, hide_input_in_errors=True)
    last_price: Annotated[Finite, Field(ge=0)]
    volume: Annotated[int, Field(ge=0)] | None = None
    last_trade_time: Annotated[int, Field(ge=0, le=253402300799000)] | None = None


class QuoteResponse(BaseModel):
    status: Literal["SUCCESS"]
    payload: Quote


class GrowwAdapter(GuardedAdapter):
    def __init__(
        self,
        gate: PaidGate,
        sender: PaidSender,
        *,
        instruments: Mapping[str, GrowwInstrument],
        entitlement: Entitlement | None = None,
        synthetic: bool = False,
    ) -> None:
        super().__init__(gate)
        self._sender, self._instruments = sender, dict(instruments)
        self._entitlement, self._synthetic = entitlement, synthetic
        self._next_request: datetime | None = None

    async def market_data(self, query: MarketQuery) -> Envelope:
        entitlement = self._entitlement
        now = self.gate.clock()
        if (
            entitlement is None
            or now.utcoffset() is None
            or now >= entitlement.token_expires_at
            or now >= entitlement.entitlement_expires_at
        ):
            raise ProviderError(ErrorCode.PERMISSION)
        instrument = self._instruments.get(query.instrument_id)
        if instrument is None:
            raise ProviderError(ErrorCode.UNSUPPORTED)
        if self._next_request is not None and now < self._next_request:
            raise ProviderError(ErrorCode.RATE_LIMITED)
        # Conservative one/sec per shared adapter; reject, never queue or retry.
        self._next_request = now + timedelta(seconds=1)
        return await self.gate.execute(
            "groww",
            Capability.MARKET,
            query,
            entitlement.subscription_reserve_inr,
            self._sender,
            "groww.quote",
            {
                "exchange": instrument.exchange,
                "segment": "CASH",
                "trading_symbol": instrument.symbol,
            },
            lambda raw: self._parse(raw, query, instrument),
        )

    def _parse(
        self, raw: bytes, query: MarketQuery, instrument: GrowwInstrument
    ) -> tuple[Envelope, Decimal | None]:
        quote = QuoteResponse.model_validate_json(raw).payload
        now = self.gate.clock()
        stamp = (
            datetime(1970, 1, 1, tzinfo=UTC) + timedelta(milliseconds=quote.last_trade_time)
            if quote.last_trade_time is not None
            else None
        )
        if stamp is not None and stamp > now:
            raise ProviderError(ErrorCode.MALFORMED)
        return Envelope(
            provider=IDENTITY,
            capability=Capability.MARKET,
            provenance=Provenance(
                source_id="groww.quote",
                record_id=query.instrument_id,
                revision=hashlib.sha256(raw).hexdigest(),
                synthetic=self._synthetic,
                event_time=stamp,
                observed_at=now,
                retrieved_at=now,
            ),
            data=MarketData(
                instrument_id=query.instrument_id,
                currency="INR",
                exchange=instrument.exchange,
                source_symbol=instrument.symbol,
                price=Value(status="present", value=quote.last_price),
                volume=Value(status="missing")
                if quote.volume is None
                else Value(status="present", value=quote.volume),
            ),
        ), None
