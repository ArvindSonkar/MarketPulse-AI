"""App readiness contract and explicit local service acceptance."""

import os
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from marketpulse_api.config import Settings, load_settings
from marketpulse_api.main import create_app


def test_dependency_outage_and_recovery():
    available = True

    async def probe():
        if not available:
            raise RuntimeError("secret must never escape")

    settings = Settings(readiness_required_dependencies=("database", "redis"))
    with TestClient(create_app(settings, {"database": probe, "redis": probe})) as client:
        assert client.get("/ready").status_code == 200
        available = False
        response = client.get("/ready")
        assert response.status_code == 503
        assert "secret" not in response.text
        assert response.json()["dependencies"]["database"]["reason"] == "check_failed"
        assert client.get("/health").status_code == 200
        available = True
        assert client.get("/ready").status_code == 200


@pytest.mark.skipif(
    os.environ.get("MARKETPULSE_LIVE_TEST") != "1", reason="explicit local services required"
)
def test_authenticated_local_services(tmp_path):
    root = Path(__file__).resolve().parents[3]
    pg = (root / "infra/secrets/postgres_password").read_text().strip()
    redis = (root / "infra/secrets/redis_password").read_text().strip()
    settings = Settings(
        database_url=SecretStr(f"postgresql://marketpulse:{pg}@127.0.0.1:5432/marketpulse"),
        redis_url=SecretStr(f"redis://:{redis}@127.0.0.1:6379/0"),
        readiness_required_dependencies=("database", "redis"),
        readiness_timeout_seconds=5,
    )
    config_file = tmp_path / "foundation.env"
    config_file.write_text(
        "DATABASE_URL="
        + settings.database_url.get_secret_value()
        + "\n"
        + "REDIS_URL="
        + settings.redis_url.get_secret_value()
        + "\n"
        + 'READINESS_REQUIRED_DEPENDENCIES=["database","redis"]\n'
        + "READINESS_TIMEOUT_SECONDS=5\n"
    )
    settings = load_settings(config_file)
    config_file.unlink()
    with TestClient(create_app(settings)) as client:
        assert client.get("/ready").status_code == 200

        if os.environ.get("MARKETPULSE_OUTAGE_TEST") == "1":
            for service, dependency in [("postgres", "database"), ("redis", "redis")]:
                command = ["docker", "compose", "-f", str(root / "infra/compose.yaml")]
                try:
                    subprocess.run(
                        command + ["stop", service], check=True, capture_output=True, timeout=60
                    )
                    response = client.get("/ready")
                    assert response.status_code == 503
                    assert response.json()["dependencies"][dependency]["status"] == "unavailable"
                    assert client.get("/health").status_code == 200
                finally:
                    subprocess.run(
                        command + ["up", "-d", "--wait", "--wait-timeout", "90", service],
                        check=True,
                        capture_output=True,
                        timeout=120,
                    )
                assert client.get("/ready").status_code == 200
