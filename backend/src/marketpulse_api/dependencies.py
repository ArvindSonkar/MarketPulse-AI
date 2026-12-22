"""Opt-in authenticated read-only dependency probes; no persistent pools."""

import asyncio
from collections.abc import Awaitable
from typing import cast

from psycopg import Connection
from redis.asyncio import Redis

from marketpulse_api.config import DependencyName, Settings
from marketpulse_api.health import ReadinessCheck


def dependency_checks(settings: Settings) -> dict[DependencyName, ReadinessCheck]:
    checks: dict[DependencyName, ReadinessCheck] = {}

    def database_sync() -> None:
        assert settings.database_url is not None
        with Connection.connect(
            settings.database_url.get_secret_value(),
            autocommit=True,
            connect_timeout=3,
            options="-c statement_timeout=3000",
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT extversion FROM pg_extension WHERE extname = 'vector'")
                if cursor.fetchone() is None:
                    raise RuntimeError("Required extension unavailable")

    async def database() -> None:
        await asyncio.to_thread(database_sync)

    async def redis() -> None:
        assert settings.redis_url is not None
        async with Redis.from_url(
            settings.redis_url.get_secret_value(), socket_connect_timeout=3, socket_timeout=3
        ) as client:
            if not await cast(Awaitable[bool], client.ping()):
                raise RuntimeError("Dependency unavailable")

    if settings.database_url and "database" in settings.readiness_required_dependencies:
        checks["database"] = database
    if settings.redis_url and "redis" in settings.readiness_required_dependencies:
        checks["redis"] = redis
    return checks
