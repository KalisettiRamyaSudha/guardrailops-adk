"""Typed application configuration and SQLite URL construction."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv(dotenv_path=".env", override=False)
class Settings(BaseSettings):
    """Runtime settings loaded from environment variables or a local .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="GUARDRAILOPS_",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "guardrailops"
    agent_name: str = "guardrail_policy_agent"
    model: str = "gemini-2.5-flash"
    session_db_path: Path = Path("./data/adk_sessions.db")
    session_db_url: str | None = None
    log_level: str = "INFO"
    max_message_chars: int = Field(default=4000, ge=128, le=20_000)

    @field_validator("app_name", "agent_name")
    @classmethod
    def validate_identifier(cls, value: str) -> str:
        if not value.isidentifier():
            raise ValueError("must be a valid Python identifier")
        return value

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, value: str) -> str:
        normalized = value.upper()
        if normalized not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ValueError("must be DEBUG, INFO, WARNING, ERROR, or CRITICAL")
        return normalized

    @property
    def database_url(self) -> str:
        """Return an ADK-compatible asynchronous SQLAlchemy database URL."""

        if self.session_db_url:
            if self.session_db_url.startswith("sqlite:///"):
                return self.session_db_url.replace("sqlite:///", "sqlite+aiosqlite:///", 1)
            return self.session_db_url

        absolute_path = self.session_db_path.expanduser().resolve()
        absolute_path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite+aiosqlite:///{absolute_path.as_posix()}"

    @property
    def database_file(self) -> Path | None:
        """Return the local SQLite file when the configured backend is file based."""

        prefix = "sqlite+aiosqlite:///"
        url = self.database_url
        if not url.startswith(prefix) or url.endswith(":memory:"):
            return None
        return Path(url.removeprefix(prefix))

    @property
    def model_credentials_configured(self) -> bool:
        """Report whether a supported Gemini or Google Cloud credential path is configured."""

        if os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY"):
            return True
        enterprise = os.getenv("GOOGLE_GENAI_USE_ENTERPRISE", "").lower() == "true"
        vertex = os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "").lower() == "true"
        return bool(os.getenv("GOOGLE_CLOUD_PROJECT") and (enterprise or vertex))


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return one cached settings object for normal application use."""

    return Settings()

