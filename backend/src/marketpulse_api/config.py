"""Typed provider selection; configuration never constitutes run authorization."""

from decimal import Decimal
from pathlib import Path
from typing import Literal, Self

from pydantic import Field, SecretStr, ValidationError, field_validator, model_validator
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
    market_data_provider: Literal["free", "groww"] = "free"
    news_provider: Literal["gdelt_rss"] = "gdelt_rss"
    llm_provider: Literal["ollama", "openai"] = "ollama"
    embedding_provider: Literal["ollama", "openai"] = "ollama"
    paid_providers_enabled: bool = False
    paid_api_calls_approved: bool = False
    paid_api_budget_inr: Decimal = Field(
        default=Decimal(0), ge=0, le=999999999999, decimal_places=6, allow_inf_nan=False
    )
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

    @field_validator("live_trading_enabled")
    @classmethod
    def require_disabled(cls, value: bool) -> bool:
        if value:
            raise ValueError("Live trading is unavailable")
        return value

    @model_validator(mode="after")
    def paid_configuration(self) -> Self:
        selected = self.market_data_provider == "groww" or "openai" in (
            self.llm_provider,
            self.embedding_provider,
        )
        requested = selected or self.paid_providers_enabled or self.paid_api_calls_approved
        requested = requested or self.paid_api_budget_inr > 0
        if requested and not (
            selected
            and self.paid_providers_enabled
            and self.paid_api_calls_approved
            and self.paid_api_budget_inr > 0
        ):
            raise ValueError("Incomplete paid configuration")
        credentials = []
        if "openai" in (self.llm_provider, self.embedding_provider):
            credentials.append(self.openai_api_key)
        if self.market_data_provider == "groww":
            credentials.append(self.groww_access_token)
        if any(secret is None or not secret.get_secret_value().strip() for secret in credentials):
            raise ValueError("Required provider credential unavailable")
        return self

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
        pass
    # Raw inputs must not be retained in exception context, even for structured logging.
    raise ConfigurationError(
        "Invalid application configuration; check documented settings"
    ) from None
