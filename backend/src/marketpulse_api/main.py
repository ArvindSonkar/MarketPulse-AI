"""Application factory; settings are loaded only during ASGI startup."""

import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass

from fastapi import FastAPI, Response

from marketpulse_api.config import DependencyName, Settings, load_settings
from marketpulse_api.dependencies import dependency_checks
from marketpulse_api.health import (
    HealthResponse,
    ReadinessCheck,
    ReadinessResponse,
    evaluate_readiness,
)


@dataclass
class ServiceState:
    settings: Settings | None = None
    started: bool = False


def create_app(
    settings: Settings | None = None,
    readiness_checks: Mapping[DependencyName, ReadinessCheck] | None = None,
) -> FastAPI:
    state = ServiceState()
    checks = dict(readiness_checks or {})

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        state.settings = (
            settings
            if settings is not None
            else load_settings(os.environ.get("MARKETPULSE_ENV_FILE"))
        )
        checks.update(
            {
                key: value
                for key, value in dependency_checks(state.settings).items()
                if key not in checks
            }
        )
        state.started = True
        try:
            yield
        finally:
            state.started = False
            state.settings = None

    app = FastAPI(title="MarketPulse API", version="0.1.0", debug=False, lifespan=lifespan)

    @app.get("/health", response_model=HealthResponse, tags=["health"])
    async def health(response: Response) -> HealthResponse:
        response.headers["Cache-Control"] = "no-store"
        return HealthResponse()

    @app.get(
        "/ready",
        response_model=ReadinessResponse,
        responses={503: {"model": ReadinessResponse}},
        tags=["health"],
    )
    async def ready(response: Response) -> ReadinessResponse:
        response.headers["Cache-Control"] = "no-store"
        current = state.settings
        if not state.started or current is None:
            response.status_code = 503
            return ReadinessResponse(status="not_ready", scope="service_only", dependencies={})
        result = await evaluate_readiness(current, checks)
        response.status_code = 200 if result.status == "ready" else 503
        return result

    return app
