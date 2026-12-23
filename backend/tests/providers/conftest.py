"""Synthetic paid fixtures: no real credentials, prices or network clients."""

import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest
from pydantic import SecretStr

from marketpulse_api.config import Settings
from marketpulse_api.providers.budget import BudgetLedger, RunApproval
from marketpulse_api.providers.contracts import Capability, TextQuery
from marketpulse_api.providers.free_transport import Response
from marketpulse_api.providers.paid_gate import PaidGate
from marketpulse_api.providers.paid_openai import MODEL, OpenAIAdapter, Pricing


@pytest.fixture
def paid():
    now = datetime(2026, 12, 23, tzinfo=UTC)
    clock = [now]
    secret = "SYNTHETIC_PAID_CREDENTIAL_ONLY"
    settings = Settings(
        llm_provider="openai",
        market_data_provider="groww",
        paid_providers_enabled=True,
        paid_api_calls_approved=True,
        paid_api_budget_inr=Decimal(1000),
        openai_api_key=SecretStr(secret),
        groww_access_token=SecretStr(secret),
    )
    approval = RunApproval(
        run_id="synthetic.run",
        provider_ids={"openai", "groww"},
        capabilities={Capability.ANALYSIS, Capability.MARKET},
        budget_inr=Decimal(1000),
        expires_at=now + timedelta(hours=1),
    )
    ledger = BudgetLedger(approval, lambda: clock[0])
    gate = PaidGate(settings, ledger, "synthetic.run", lambda: clock[0])
    pricing = Pricing(
        version="openai.2026-12-23.standard.v1",
        model=MODEL,
        inr_micro_per_usd=100000000,
        expires_at=now + timedelta(hours=1),
    )
    payload = {
        "model": MODEL,
        "status": "completed",
        "output": [
            {
                "type": "message",
                "role": "assistant",
                "status": "completed",
                "content": [
                    {
                        "type": "output_text",
                        "text": json.dumps({"summary": "Synthetic summary only"}),
                    }
                ],
            }
        ],
        "usage": {"input_tokens": 100, "output_tokens": 20, "total_tokens": 120},
    }
    state = SimpleNamespace(
        now=now,
        clock=clock,
        secret=secret,
        settings=settings,
        approval=approval,
        ledger=ledger,
        gate=gate,
        pricing=pricing,
        payload=payload,
        calls=[],
        status=200,
        error=None,
    )

    async def sender(operation, body, credential):
        state.calls.append((operation, body))
        assert credential.get_secret_value() == secret
        if state.error:
            raise state.error
        return Response(state.status, json.dumps(state.payload).encode())

    state.sender = sender
    state.adapter = OpenAIAdapter(gate, sender, model=MODEL, pricing=pricing, synthetic=True)
    state.query = TextQuery(
        request_id="synthetic.request",
        input_record_id="synthetic.input",
        text="Synthetic untrusted article",
        as_of=now,
    )
    return state
