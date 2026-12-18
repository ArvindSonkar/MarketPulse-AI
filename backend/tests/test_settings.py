"""Configuration failures must be safe and must not enable paid or live activity."""

from pathlib import Path

import pytest

from marketpulse_api.config import ConfigurationError, load_settings


def test_free_defaults_without_credentials() -> None:
    settings = load_settings()
    assert settings.market_data_provider == "free"
    assert settings.llm_provider == settings.embedding_provider == "ollama"
    assert not settings.paid_providers_enabled
    assert not settings.paid_api_calls_approved
    assert settings.paid_api_budget_inr == 0
    assert settings.trading_mode == "paper"
    assert not settings.live_trading_enabled
    assert settings.readiness_required_dependencies == ()


def test_shared_example_is_valid() -> None:
    settings = load_settings(Path(__file__).resolve().parents[2] / ".env.example")
    assert settings.database_url is not None
    assert settings.readiness_required_dependencies == ()
    assert not settings.paid_providers_enabled


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("APP_ENV", "invalid"),
        ("LOG_LEVEL", "invalid"),
        ("MARKET_DATA_PROVIDER", "groww"),
        ("LLM_PROVIDER", "openai"),
        ("PAID_PROVIDERS_ENABLED", "true"),
        ("PAID_API_CALLS_APPROVED", "1"),
        ("PAID_API_BUDGET_INR", "1"),
        ("PAID_API_BUDGET_INR", "-1"),
        ("PAID_API_BUDGET_INR", "NaN"),
        ("LIVE_TRADING_ENABLED", "true"),
        ("TRADING_MODE", "live"),
        ("READINESS_TIMEOUT_SECONDS", "0"),
        ("READINESS_TIMEOUT_SECONDS", "NaN"),
        ("READINESS_REQUIRED_DEPENDENCIES", '["unknown"]'),
        ("READINESS_REQUIRED_DEPENDENCIES", '["database", "database"]'),
        ("READINESS_REQUIRED_DEPENDENCIES", "not-json"),
    ],
)
def test_invalid_configuration_is_rejected(monkeypatch, key, value) -> None:
    monkeypatch.setenv(key, value)
    with pytest.raises(ConfigurationError, match="Invalid application configuration") as error:
        load_settings()
    assert value not in str(error.value) or value in {"1", "0"}


def test_credentials_remain_redacted_and_do_not_enable_services(monkeypatch) -> None:
    secret = "SYNTHETIC_CREDENTIAL_DO_NOT_USE"
    for key in ("OPENAI_API_KEY", "GROWW_API_KEY", "GROWW_API_SECRET", "GROWW_ACCESS_TOKEN"):
        monkeypatch.setenv(key, secret)
    monkeypatch.setenv("DATABASE_URL", "postgresql://example:" + secret + "@localhost/example")
    settings = load_settings()
    assert secret not in repr(settings)
    assert secret not in settings.model_dump_json()
    assert not settings.paid_providers_enabled
    assert settings.market_data_provider == "free"


def test_invalid_secret_like_value_is_not_in_error(monkeypatch) -> None:
    secret = "SYNTHETIC_INVALID_INPUT_DO_NOT_USE"
    monkeypatch.setenv("APP_ENV", secret)
    with pytest.raises(ConfigurationError) as error:
        load_settings()
    assert secret not in str(error.value)
    assert error.value.__suppress_context__


def test_explicit_dotenv_and_process_precedence(tmp_path, monkeypatch) -> None:
    dotenv = tmp_path / "settings.env"
    dotenv.write_text("APP_ENV=test\nLOG_LEVEL=WARNING\n", encoding="utf-8")
    monkeypatch.setenv("LOG_LEVEL", "ERROR")
    assert load_settings(dotenv).app_env == "test"
    assert load_settings(dotenv).log_level == "ERROR"


def test_no_implicit_dotenv_search(tmp_path, monkeypatch) -> None:
    (tmp_path / ".env").write_text("APP_ENV=invalid\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert load_settings().app_env == "development"


def test_missing_explicit_file_fails_without_path_leak(tmp_path) -> None:
    path = tmp_path / "SYNTHETIC_PRIVATE_FILENAME.env"
    with pytest.raises(ConfigurationError) as error:
        load_settings(path)
    assert str(path) not in str(error.value)
