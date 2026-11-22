"""Application configuration.

Settings are loaded from the process environment (and an optional `.env`
file). `database_url` and `secret_key` have no defaults: a deployment missing
them fails at startup with a validation error instead of serving with a
half-configured security model.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="DALFK_",
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: Literal["development", "test", "production"] = "development"
    log_level: str = "INFO"

    # Required: no accidental production fallbacks.
    database_url: str
    secret_key: SecretStr

    media_root: Path = Path("media")
    web_static_root: Path = Path("../data/web-static")
    admin_root: Path = Path("../data/admin")

    otel_enabled: bool = True
    sql_echo: bool = False

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings instance (fails fast when invalid)."""
    # pydantic-settings populates required fields from the environment; pyright
    # cannot see that source of truth, so the call-arg report is suppressed.
    return Settings()  # pyright: ignore[reportCallIssue]
