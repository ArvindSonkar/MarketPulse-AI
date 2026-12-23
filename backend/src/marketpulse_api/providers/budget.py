"""Process-local run budget. Share one ledger across every dispatch in an approved run."""

from collections.abc import Callable
from datetime import datetime
from decimal import Decimal
from threading import Lock
from typing import Annotated

from pydantic import AwareDatetime, Field

from marketpulse_api.providers.contracts import Capability, Contract, Identifier
from marketpulse_api.providers.registry import ErrorCode, ProviderError

Money = Annotated[
    Decimal, Field(strict=True, gt=0, le=999999999999, decimal_places=6, allow_inf_nan=False)
]


class RunApproval(Contract):
    """Injected by a trusted caller after approval, never loaded from environment."""

    run_id: Identifier
    provider_ids: frozenset[Identifier] = Field(min_length=1)
    budget_inr: Money
    expires_at: AwareDatetime
    capabilities: frozenset[Capability] = frozenset()


def valid_money(amount: Decimal, *, zero: bool = False) -> bool:
    if not isinstance(amount, Decimal) or not amount.is_finite():
        return False
    exponent = amount.as_tuple().exponent
    return (
        (amount >= 0 if zero else amount > 0)
        and amount <= 999999999999
        and isinstance(exponent, int)
        and exponent >= -6
    )


def micro_inr(amount: Decimal) -> int:
    """Exact integer accounting, independent of ambient Decimal precision."""
    numerator, denominator = amount.as_integer_ratio()
    return numerator * 1000000 // denominator


class BudgetLedger:
    """Atomic reservations; uncertain/cancelled requests retain the entire bound.

    Not durable or distributed. A restart requires a newly approved run and cap;
    never reconstruct this ledger to resume a partially spent approval.
    """

    def __init__(self, approval: RunApproval, clock: Callable[[], datetime]) -> None:
        self._approval = approval
        self._clock = clock
        self._lock = Lock()
        self._reserved: dict[int, int] = {}
        self._spent = 0
        self._next = 0
        self._halted = False

    @property
    def approval(self) -> RunApproval:
        return self._approval

    @property
    def committed_inr(self) -> Decimal:
        with self._lock:
            total = self._spent + sum(self._reserved.values())
            return Decimal(f"{total // 1000000}.{total % 1000000:06d}")

    def reserve(self, run_id: str, provider_id: str, bound: Decimal, cap: Decimal) -> int:
        with self._lock:
            now = self._clock()
            if (
                self._halted
                or run_id != self.approval.run_id
                or provider_id not in self.approval.provider_ids
                or now.utcoffset() is None
                or now >= self.approval.expires_at
                or not valid_money(bound)
                or not valid_money(cap)
                or not valid_money(self.approval.budget_inr)
                or self._spent + sum(self._reserved.values()) + micro_inr(bound)
                > min(micro_inr(cap), micro_inr(self.approval.budget_inr))
            ):
                raise ProviderError(ErrorCode.PERMISSION)
            self._next += 1
            self._reserved[self._next] = micro_inr(bound)
            return self._next

    def settle(self, ticket: int, actual_inr: Decimal | None = None) -> None:
        """Only trusted accounting may refund a known charge below its bound.

        Unknown outcomes keep the bound. Invalid/over-bound reports halt the run
        and never release budget. Reservations cannot be settled twice.
        """
        with self._lock:
            bound = self._reserved.get(ticket)
            if bound is None:
                raise ProviderError(ErrorCode.PERMISSION)
            if actual_inr is not None and (
                not valid_money(actual_inr, zero=True) or micro_inr(actual_inr) > bound
            ):
                self._halted = True
                if valid_money(actual_inr, zero=True):
                    self._spent += micro_inr(actual_inr)
                    del self._reserved[ticket]
                raise ProviderError(ErrorCode.PERMISSION)
            self._spent += bound if actual_inr is None else micro_inr(actual_inr)
            del self._reserved[ticket]
