"""Explicit metadata registry and safe provider-independent boundary failures."""

from collections.abc import Iterable
from enum import StrEnum

from pydantic import ValidationError

from marketpulse_api.providers.contracts import Capability, Envelope, Identity


class ErrorCode(StrEnum):
    UNSUPPORTED = "unsupported_capability"
    UNKNOWN_PROVIDER = "unknown_provider"
    MALFORMED = "malformed_response"
    RATE_LIMITED = "rate_limited"
    TIMEOUT = "timeout"
    UNAVAILABLE = "unavailable"
    AUTHENTICATION = "authentication"
    PERMISSION = "permission_denied"
    INTERNAL = "internal_error"


class ProviderError(Exception):
    """Only allowlisted codes; no raw response/configuration/message attributes."""

    def __init__(self, code: ErrorCode) -> None:
        self.code = ErrorCode(code)
        super().__init__(self.code.value)


def map_error(error: Exception, *, status: int | None = None) -> ProviderError:
    if status == 429:
        code = ErrorCode.RATE_LIMITED
    elif status == 401:
        code = ErrorCode.AUTHENTICATION
    elif status == 403:
        code = ErrorCode.PERMISSION
    elif isinstance(error, ValidationError):
        code = ErrorCode.MALFORMED
    elif isinstance(error, TimeoutError):
        code = ErrorCode.TIMEOUT
    elif isinstance(error, ConnectionError) or (status is not None and 500 <= status < 600):
        code = ErrorCode.UNAVAILABLE
    else:
        code = ErrorCode.INTERNAL
    return ProviderError(code)


def parse_response(raw: object) -> Envelope:
    try:
        result = Envelope.model_validate(raw)
    except ValidationError:
        result = None
    # Raise outside the handler so the raw validation input is not retained as context.
    if result is None:
        raise ProviderError(ErrorCode.MALFORMED)
    return result


class CapabilityRegistry:
    def __init__(self, providers: Iterable[Identity] = ()) -> None:
        self._providers: dict[str, Identity] = {}
        for provider in providers:
            if provider.provider_id in self._providers:
                raise ValueError("Duplicate provider identity")
            self._providers[provider.provider_id] = provider

    def require(self, provider_id: str, capability: Capability) -> Identity:
        provider = self._providers.get(provider_id)
        if provider is None:
            raise ProviderError(ErrorCode.UNKNOWN_PROVIDER)
        if capability not in provider.capabilities:
            raise ProviderError(ErrorCode.UNSUPPORTED)
        return provider
