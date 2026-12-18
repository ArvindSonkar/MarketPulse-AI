"""Exercise ASGI lifespan, readiness failures and secret-safe response contracts."""

import asyncio
import importlib

import pytest
from fastapi.testclient import TestClient

from marketpulse_api.config import ConfigurationError, Settings
from marketpulse_api.main import create_app


def test_health_and_service_only_readiness() -> None:
    with TestClient(create_app()) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json() == {"status": "ok", "service": "marketpulse-api"}
        ready = client.get("/ready")
        assert ready.status_code == 200
        assert ready.json() == {"status": "ready", "scope": "service_only", "dependencies": {}}
        assert ready.headers["cache-control"] == "no-store"


def test_no_false_readiness_without_startup_or_after_shutdown() -> None:
    app = create_app()
    assert TestClient(app).get("/ready").status_code == 503
    with TestClient(app) as client:
        assert client.get("/ready").status_code == 200
    assert TestClient(app).get("/ready").status_code == 503


def test_required_dependency_without_adapter_fails_closed(monkeypatch) -> None:
    monkeypatch.setenv("READINESS_REQUIRED_DEPENDENCIES", '["database"]')
    with TestClient(create_app()) as client:
        response = client.get("/ready")
        assert response.status_code == 503
        assert response.json()["dependencies"]["database"] == {
            "status": "unavailable",
            "reason": "check_not_registered",
        }
        assert client.get("/health").status_code == 200


def test_dependency_outage_and_recovery_are_live_and_redacted(caplog) -> None:
    available = False
    secret = "SYNTHETIC_DATABASE_PASSWORD_DO_NOT_USE"

    async def database_check() -> None:
        if not available:
            raise ConnectionError("postgresql://example:" + secret + "@localhost/example")

    app = create_app(
        Settings(readiness_required_dependencies=("database",)), {"database": database_check}
    )
    with TestClient(app) as client:
        response = client.get("/ready")
        assert response.status_code == 503
        assert response.json()["dependencies"]["database"]["reason"] == "check_failed"
        assert secret not in response.text
        assert secret not in caplog.text
        available = True
        assert client.get("/ready").status_code == 200


def test_slow_dependency_times_out() -> None:
    async def slow_check() -> None:
        await asyncio.sleep(60)

    app = create_app(
        Settings(readiness_required_dependencies=("redis",), readiness_timeout_seconds=0.01),
        {"redis": slow_check},
    )
    with TestClient(app) as client:
        response = client.get("/ready")
        assert response.status_code == 503
        assert response.json()["dependencies"]["redis"]["reason"] == "check_timed_out"


def test_unrequired_check_is_never_called() -> None:
    calls = []

    async def unused_check() -> None:
        calls.append(True)
        raise AssertionError("Unrequired dependency called")

    with TestClient(create_app(readiness_checks={"database": unused_check})) as client:
        assert client.get("/ready").status_code == 200
    assert calls == []


def test_startup_fails_with_redacted_configuration_error(monkeypatch, caplog) -> None:
    secret = "SYNTHETIC_BAD_ENVIRONMENT_DO_NOT_USE"
    monkeypatch.setenv("APP_ENV", secret)
    with pytest.raises(ConfigurationError) as error, TestClient(create_app()):
        pass
    assert secret not in str(error.value)
    assert secret not in caplog.text


def test_import_does_not_load_configuration(monkeypatch) -> None:
    monkeypatch.setenv("APP_ENV", "invalid")
    module = importlib.import_module("marketpulse_api.main")
    importlib.reload(module)
    # Factory construction is also side-effect free; validation happens on startup.
    assert module.create_app().debug is False


def test_credentials_do_not_trigger_network_on_startup_or_health(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "SYNTHETIC_OPENAI_CREDENTIAL")
    monkeypatch.setenv("GROWW_ACCESS_TOKEN", "SYNTHETIC_GROWW_CREDENTIAL")
    with TestClient(create_app()) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 200


def test_explicit_env_file_is_loaded_at_startup(tmp_path, monkeypatch) -> None:
    dotenv = tmp_path / "settings.env"
    dotenv.write_text('READINESS_REQUIRED_DEPENDENCIES=["redis"]\n', encoding="utf-8")
    monkeypatch.setenv("MARKETPULSE_ENV_FILE", str(dotenv))
    with TestClient(create_app()) as client:
        assert client.get("/ready").status_code == 503
