"""Health contracts and bounded dependency readiness evaluation."""

import asyncio
from collections.abc import Awaitable, Callable, Mapping
from typing import Literal

from pydantic import BaseModel

from marketpulse_api.config import DependencyName, Settings

ReadinessCheck = Callable[[], Awaitable[None]]


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    service: Literal["marketpulse-api"] = "marketpulse-api"


class DependencyStatus(BaseModel):
    status: Literal["ready", "unavailable"]
    reason: Literal["check_not_registered", "check_failed", "check_timed_out"] | None = None


class ReadinessResponse(BaseModel):
    status: Literal["ready", "not_ready"]
    scope: Literal["service_only", "required_dependencies"]
    dependencies: dict[DependencyName, DependencyStatus]


async def evaluate_readiness(
    settings: Settings, checks: Mapping[DependencyName, ReadinessCheck]
) -> ReadinessResponse:
    results: dict[DependencyName, DependencyStatus] = {}
    for name in settings.readiness_required_dependencies:
        check = checks.get(name)
        if check is None:
            results[name] = DependencyStatus(status="unavailable", reason="check_not_registered")
            continue
        try:
            async with asyncio.timeout(settings.readiness_timeout_seconds):
                await check()
        except TimeoutError:
            results[name] = DependencyStatus(status="unavailable", reason="check_timed_out")
        except Exception:
            # Exception messages may contain DSNs/tokens. Never return or log them.
            results[name] = DependencyStatus(status="unavailable", reason="check_failed")
        else:
            results[name] = DependencyStatus(status="ready")
    ready = all(result.status == "ready" for result in results.values())
    return ReadinessResponse(
        status="ready" if ready else "not_ready",
        scope="required_dependencies" if results else "service_only",
        dependencies=results,
    )
