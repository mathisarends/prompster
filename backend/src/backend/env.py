from enum import StrEnum
from typing import Literal

from fastapi_canon.integrations.settings import Settings
from pydantic import Field, field_validator
from pydantic_settings import SettingsConfigDict


class _EnvironmentMode(StrEnum):
    DEV = "dev"
    PROD = "prod"


type _LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class AppSettings(Settings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )


class EnvSettings(AppSettings):
    env: _EnvironmentMode = Field(
        default=_EnvironmentMode.DEV,
        description="dev or prod. prod hides the API docs and logs JSON.",
    )
    frontend_base_url: str = Field(
        default="http://127.0.0.1:5173",
        description="Origin of the frontend, for CORS, cookies and sign-in popups.",
    )

    @property
    def is_dev(self) -> bool:
        return self.env == _EnvironmentMode.DEV

    @property
    def is_prod(self) -> bool:
        return self.env == _EnvironmentMode.PROD

    @property
    def allowed_origins(self) -> list[str]:
        return [self.frontend_base_url]

    @field_validator("frontend_base_url")
    @classmethod
    def validate_frontend_url(cls, value: str) -> str:
        if not value.startswith(("http://", "https://")):
            raise ValueError("Frontend URL must start with http:// or https://")
        return value.rstrip("/")


class LoggingLevelSettings(AppSettings):
    env: _EnvironmentMode = _EnvironmentMode.DEV
    log_level: _LogLevel | None = Field(
        default=None,
        description=(
            "DEBUG, INFO, WARNING, ERROR or CRITICAL. "
            "Default: DEBUG in dev and INFO in prod."
        ),
    )

    @property
    def is_dev(self) -> bool:
        return self.env == _EnvironmentMode.DEV

    @property
    def effective_log_level(self) -> _LogLevel:
        return self.log_level or ("DEBUG" if self.is_dev else "INFO")

    @field_validator("log_level", mode="before")
    @classmethod
    def validate_log_level(cls, value: str | None) -> str | None:
        if value is None:
            return None

        normalized = str(value).strip().upper()
        if not normalized:
            return None
        return normalized
