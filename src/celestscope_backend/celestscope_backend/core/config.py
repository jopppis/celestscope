"""Configuration module.

Initial version from https://github.com/fastapi/full-stack-fastapi-template
"""

import secrets
import warnings
from typing import Annotated, Literal, Self

from pydantic import (
    AnyUrl,
    BeforeValidator,
    EmailStr,
    PostgresDsn,
    computed_field,
    model_validator,
)
from pydantic_core import MultiHostUrl
from pydantic_settings import BaseSettings, SettingsConfigDict

USD_TO_EUR = 0.86


def parse_cors(v: str | list[str]) -> list[str] | str:
    """Parse CORS origins."""
    if isinstance(v, str) and not v.startswith("["):
        return [i.strip() for i in v.split(",")]
    if isinstance(v, list | str):
        return v
    raise ValueError(v)


class Settings(BaseSettings):
    """Settings for the application."""

    # Generic things
    PROJECT_NAME: str = "CelestScope"
    model_config = SettingsConfigDict(
        env_file=(".env", ".env.local"),
        env_ignore_empty=True,
        extra="ignore",
    )
    API_V1_STR: str = "/api/v1"

    # Logging
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    LOG_FORMAT: Literal["json", "text"] = "text"
    SERVICE_NAME: Literal["backend", "scheduler"] = "backend"
    SECRET_KEY: str = secrets.token_urlsafe(32)
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 90
    LOGIN_RATE_LIMIT: str = "5/minute"
    ACCOUNT_LOCKOUT_THRESHOLD: int = 5
    ACCOUNT_LOCKOUT_DURATION_MINUTES: int = 15
    TILE_TOKEN_RATE_LIMIT: str = "10/minute"  # noqa: S105
    TILE_RATE_LIMIT: str = "500/minute"
    FRONTEND_HOST: str = "http://localhost:5173"
    ENVIRONMENT: Literal["local", "staging", "production"] = "local"

    # Initial super user
    FIRST_SUPERUSER: EmailStr | None = None
    FIRST_SUPERUSER_PASSWORD: str | None = None

    # DB
    POSTGRES_SERVER: str | None = "db"
    POSTGRES_PORT: int | None = 5432
    POSTGRES_USER: str | None = None
    POSTGRES_PASSWORD: str | None = None
    POSTGRES_DB: str | None = None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def sqlalchemy_database_uri(self) -> PostgresDsn:
        """Get SQLAlchemy database URI."""
        required_vars = {
            "POSTGRES_SERVER": self.POSTGRES_SERVER,
            "POSTGRES_PORT": self.POSTGRES_PORT,
            "POSTGRES_USER": self.POSTGRES_USER,
            "POSTGRES_PASSWORD": self.POSTGRES_PASSWORD,
            "POSTGRES_DB": self.POSTGRES_DB,
        }
        missing = [name for name, value in required_vars.items() if value is None]
        if missing:
            raise ValueError(
                f"Missing required PostgreSQL environment variables: {', '.join(missing)}"
            )

        return MultiHostUrl.build(  # type: ignore
            scheme="postgresql+psycopg",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD,
            host=self.POSTGRES_SERVER,
            port=self.POSTGRES_PORT,
            path=self.POSTGRES_DB,
        )

    # LLM Integration
    ANTHROPIC_API_KEY: str | None = None
    ANTHROPIC_MODEL: str = "claude-sonnet-4-6"
    ANTHROPIC_MAX_TOKENS: int = 1024
    MAX_LLM_IMAGE_SIZE: int = 1024

    # Global LLM Budget (monthly, in EUR cents)
    LLM_MONTHLY_COST_LIMIT_CENTS: int = 500  # €5 default

    # Token costs in EUR cents per 1M tokens (Anthropic USD rates * EUR conversion)
    LLM_INPUT_TOKEN_COST_CENTS_PER_M: int = int(300 * USD_TO_EUR)
    LLM_OUTPUT_TOKEN_COST_CENTS_PER_M: int = int(1500 * USD_TO_EUR)

    # S3 Storage for our assets (S3-compatible)
    STORAGE_S3_ENDPOINT: str | None = None
    STORAGE_S3_ACCESS_KEY: str | None = None
    STORAGE_S3_SECRET_KEY: str | None = None
    STORAGE_S3_BUCKET: str = "celestscope-production"

    # Email
    SMTP_TLS: bool = True
    SMTP_PORT: int = 587
    SMTP_HOST: str | None = None
    SMTP_USER: str | None = None
    SMTP_PASSWORD: str | None = None
    EMAILS_FROM_EMAIL: EmailStr | None = None
    EMAILS_FROM_NAME: str | None = "CelestScope"
    EMAIL_RESET_TOKEN_EXPIRE_HOURS: int = 48
    EMAIL_GLOBAL_RATE_LIMIT_PER_HOUR: int = 30
    EMAIL_RATE_LIMIT_MINUTES: int = 15
    NOTIFICATION_DEBOUNCE_MINUTES: int = 5

    # Push Notifications
    VAPID_PRIVATE_KEY: str | None = None
    VAPID_PUBLIC_KEY: str | None = None
    VAPID_CLAIM_EMAIL: EmailStr | None = None

    @model_validator(mode="after")
    def _set_default_emails_from(self) -> Self:
        if not self.EMAILS_FROM_NAME:
            self.EMAILS_FROM_NAME = self.PROJECT_NAME
        return self

    @computed_field  # type: ignore[prop-decorator]
    @property
    def emails_enabled(self) -> bool:
        """Check if email is configured."""
        return bool(self.SMTP_HOST and self.EMAILS_FROM_EMAIL)

    # CORS origins
    BACKEND_CORS_ORIGINS: Annotated[
        list[AnyUrl] | str, BeforeValidator(parse_cors)
    ] = []

    @computed_field  # type: ignore[prop-decorator]
    @property
    def all_cors_origins(self) -> list[str]:
        """Get list of all allowed CORS origins."""
        return [str(origin).rstrip("/") for origin in self.BACKEND_CORS_ORIGINS] + [
            self.FRONTEND_HOST
        ]

    def _check_default_secret(self, var_name: str, value: str | None) -> None:
        """Make sure the secret variable is properly configured."""
        if value == "changethis":
            message = (
                f'The value of {var_name} is "changethis", '
                "for security, please change it, at least for deployments."
            )
            if self.ENVIRONMENT == "local":
                warnings.warn(message, stacklevel=1)
            else:
                raise ValueError(message)

    @model_validator(mode="after")
    def _enforce_non_default_secrets(self) -> Self:
        """Make sure the secret variables are properly configured."""
        self._check_default_secret("SECRET_KEY", self.SECRET_KEY)
        self._check_default_secret("POSTGRES_PASSWORD", self.POSTGRES_PASSWORD)
        self._check_default_secret(
            "FIRST_SUPERUSER_PASSWORD", self.FIRST_SUPERUSER_PASSWORD
        )
        self._check_default_secret("ALTCHA_HMAC_KEY", self.ALTCHA_HMAC_KEY)

        return self

    # Scheduler worker
    SCHEDULER_URL: str = "http://scheduler:8001"

    # Sentinel Hub (for Sentinel-2 basemap tiles)
    SENTINEL_HUB_INSTANCE_ID: str | None = None
    SENTINEL_HUB_LAYER: str = "TRUE_COLOR"

    # Testing
    USE_PERSISTENT_TEST_DB_CONTAINER: bool = False

    # ALTCHA CAPTCHA
    ALTCHA_ENABLED: bool = True
    ALTCHA_HMAC_KEY: str | None = None  # Falls back to SECRET_KEY if not set
    ALTCHA_MAX_NUMBER: int = 1000000  # Proof-of-work complexity
    ALTCHA_EXPIRE_MINUTES: int = 5  # Challenge expiration

    @computed_field  # type: ignore[prop-decorator]
    @property
    def altcha_hmac_key(self) -> str:
        """Get ALTCHA HMAC key, falling back to SECRET_KEY."""
        return self.ALTCHA_HMAC_KEY or self.SECRET_KEY


settings = Settings()
