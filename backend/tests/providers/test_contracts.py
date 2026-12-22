"""Deterministic synthetic contract fixtures; no adapters or network calls."""

import copy
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from marketpulse_api.providers.contracts import Capability, Envelope, Identity, Value
from marketpulse_api.providers.registry import (
    CapabilityRegistry,
    ErrorCode,
    ProviderError,
    map_error,
    parse_response,
)


@pytest.fixture
def synthetic():
    return {
        "provider": {
            "provider_id": "synthetic.fixture",
            "version": "1",
            "capabilities": ["market_data", "news", "analysis", "embeddings"],
        },
        "capability": "market_data",
        "provenance": {
            "source_id": "synthetic.source",
            "record_id": "record.1",
            "revision": "1",
            "synthetic": True,
            "event_time": "2026-01-01T09:00:00+05:30",
            "observed_at": "2026-01-01T04:00:00Z",
            "retrieved_at": "2026-01-01T04:01:00Z",
        },
        "data": {
            "kind": "market_data",
            "instrument_id": "SYNTHETIC.ONLY",
            "currency": "INR",
            "price": {"status": "present", "value": 0.0},
            "volume": {"status": "present", "value": 0},
        },
    }


@pytest.mark.parametrize(
    "data",
    [
        {"kind": "news", "headline": "Synthetic fixture only", "text": {"status": "missing"}},
        {
            "kind": "analysis",
            "input_record_id": "record.1",
            "model_version": "synthetic.1",
            "summary": {"status": "unavailable"},
        },
        {
            "kind": "embeddings",
            "input_record_id": "record.1",
            "model_version": "synthetic.1",
            "dimensions": 2,
            "vector": {"status": "present", "value": [0.0, 1.0]},
        },
    ],
)
def test_all_contracts_roundtrip(synthetic, data):
    synthetic.update(data=data, capability=data["kind"])
    parsed = parse_response(synthetic)
    assert Envelope.model_validate_json(parsed.model_dump_json()) == parsed
    assert parsed.provenance.synthetic is True


def test_zero_and_point_in_time_revision(synthetic):
    parsed = parse_response(synthetic)
    assert parsed.data.kind == "market_data"
    assert parsed.data.price.value == 0
    assert not parsed.provenance.available_as_of(datetime(2026, 1, 1, 4, tzinfo=UTC))
    assert parsed.provenance.available_as_of(datetime(2026, 1, 1, 4, 1, tzinfo=UTC))
    revised = copy.deepcopy(synthetic)
    revised["provenance"].update(revision="2", retrieved_at="2026-01-02T04:01:00Z")
    assert not parse_response(revised).provenance.available_as_of(
        datetime(2026, 1, 1, 5, tzinfo=UTC)
    )
    with pytest.raises(ValueError):
        parsed.provenance.available_as_of(datetime(2026, 1, 2))


@pytest.mark.parametrize("status", ["missing", "unavailable", "unsupported"])
def test_absence_not_zero(status):
    assert Value[float](status=status).value is None
    with pytest.raises(ValidationError):
        Value[float](status=status, value=0)
    with pytest.raises(ValidationError):
        Value[float](status="present")


@pytest.mark.parametrize(
    "mutation",
    [
        "naive",
        "order",
        "source",
        "identity",
        "capability",
        "nan",
        "extra",
        "dimensions",
        "bool_volume",
    ],
)
def test_malformed_is_redacted(synthetic, mutation):
    if mutation == "naive":
        synthetic["provenance"]["event_time"] = "2026-01-01T09:00:00"
    elif mutation == "order":
        synthetic["provenance"]["observed_at"] = "2027-01-01T00:00:00Z"
    elif mutation == "source":
        synthetic["provenance"]["source_id"] = ""
    elif mutation == "identity":
        synthetic["provider"]["provider_id"] = "https://user:SECRET@example.test"
    elif mutation == "capability":
        synthetic["provider"]["capabilities"] = []
    elif mutation == "nan":
        synthetic["data"]["price"]["value"] = float("nan")
    elif mutation == "extra":
        synthetic["SECRET"] = "credential"
    elif mutation == "bool_volume":
        synthetic["data"]["volume"]["value"] = True
    else:
        synthetic.update(
            capability="embeddings",
            data={
                "kind": "embeddings",
                "input_record_id": "r",
                "model_version": "1",
                "dimensions": 2,
                "vector": {"status": "present", "value": [1.0]},
            },
        )
    with pytest.raises(ProviderError) as captured:
        parse_response(synthetic)
    assert captured.value.code == ErrorCode.MALFORMED
    assert "SECRET" not in repr(captured.value)
    assert captured.value.__context__ is None


@pytest.mark.parametrize(
    "status,code",
    [
        (429, ErrorCode.RATE_LIMITED),
        (401, ErrorCode.AUTHENTICATION),
        (403, ErrorCode.PERMISSION),
        (503, ErrorCode.UNAVAILABLE),
        (None, ErrorCode.INTERNAL),
    ],
)
def test_error_mapping(status, code):
    error = map_error(RuntimeError("password=SECRET"), status=status)
    assert error.code == code
    assert "SECRET" not in str(error) + repr(error)
    assert error.__context__ is None


def test_transport_errors():
    assert map_error(TimeoutError("SECRET")).code == ErrorCode.TIMEOUT
    assert map_error(ConnectionError("SECRET")).code == ErrorCode.UNAVAILABLE


def test_registry(synthetic):
    identity = Identity.model_validate(synthetic["provider"])
    registry = CapabilityRegistry([identity])
    assert registry.require(identity.provider_id, Capability.NEWS) == identity
    with pytest.raises(ValueError):
        CapabilityRegistry([identity, identity])
    with pytest.raises(ProviderError) as error:
        registry.require("unknown", Capability.NEWS)
    assert error.value.code == ErrorCode.UNKNOWN_PROVIDER
    limited = Identity(provider_id="limited", version="1", capabilities=frozenset())
    with pytest.raises(ProviderError) as error:
        CapabilityRegistry([limited]).require("limited", Capability.NEWS)
    assert error.value.code == ErrorCode.UNSUPPORTED
