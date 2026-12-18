"""Typed, free-only configuration for the service skeleton."""

from decimal import Decimal
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict, SettingsError

DependencyName = Literal["database", "redis"]


class ConfigurationError(RuntimeError):
    """A deliberately redacted configuration failure safe for startup logs."""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=None,
        extra="ignore",  # The shared example also describes future services.
        frozen=True,
        hide_input_in_errors=True,
    )

    app_env: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    market_data_provider: Literal["free"] = "free"
    news_provider: Literal["gdelt_rss"] = "gdelt_rss"
    llm_provider: Literal["ollama"] = "ollama"
    embedding_provider: Literal["ollama"] = "ollama"
    paid_providers_enabled: bool = False
    paid_api_calls_approved: bool = False
    paid_api_budget_inr: Decimal = Field(default=Decimal(0), ge=0, le=0, allow_inf_nan=False)
    trading_mode: Literal["paper"] = "paper"
    live_trading_enabled: bool = False

    # Credentials are accepted/redacted but never used to activate any integration.
    database_url: SecretStr | None = Field(default=None, repr=False)
    redis_url: SecretStr | None = Field(default=None, repr=False)
    openai_api_key: SecretStr | None = Field(default=None, repr=False)
    groww_api_key: SecretStr | None = Field(default=None, repr=False)
    groww_api_secret: SecretStr | None = Field(default=None, repr=False)
    groww_access_token: SecretStr | None = Field(default=None, repr=False)
    free_market_data_api_key: SecretStr | None = Field(default=None, repr=False)
    auth_secret: SecretStr | None = Field(default=None, repr=False)

    readiness_required_dependencies: tuple[DependencyName, ...] = ()
    readiness_timeout_seconds: float = Field(default=0.5, gt=0, le=10, allow_inf_nan=False)

    @field_validator("paid_providers_enabled", "paid_api_calls_approved", "live_trading_enabled")
    @classmethod
    def require_disabled(cls, value: bool) -> bool:
        if value:
            raise ValueError("Paid services and live trading are unavailable in this skeleton")
        return value

    @field_validator("readiness_required_dependencies")
    @classmethod
    def unique_dependencies(cls, value: tuple[DependencyName, ...]) -> tuple[DependencyName, ...]:
        if len(value) != len(set(value)):
            raise ValueError("Readiness dependencies must be unique")
        return value


def load_settings(env_file: str | Path | None = None) -> Settings:
    """Read process environment plus an explicitly selected dotenv file.

    Process environment takes precedence. No dotenv search or external service
    access occurs. Never include raw validation inputs in a startup exception.
    """
    try:
        if env_file is not None and not Path(env_file).is_file():
            raise ConfigurationError("Configuration file is unavailable")
        return Settings(_env_file=env_file)
    except (ValidationError, SettingsError, OSError, UnicodeError):
        raise ConfigurationError(
            "Invalid application configuration; check documented settings"
        ) from None
