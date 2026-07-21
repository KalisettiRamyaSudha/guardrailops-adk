"""Pydantic request and response contracts for the API."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

SAFE_ID_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$"


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=20_000)
    user_id: str = Field(default="demo-user", pattern=SAFE_ID_PATTERN)
    session_id: str | None = Field(default=None, pattern=SAFE_ID_PATTERN)

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("message must contain non-whitespace characters")
        return stripped


class ChatResponse(BaseModel):
    request_id: str
    user_id: str
    session_id: str
    session_created: bool
    answer: str
    model: str


class HealthResponse(BaseModel):
    status: str
    app_name: str
    model: str
    model_credentials_configured: bool
    session_backend: str
    database_file_exists: bool | None


class SessionSummary(BaseModel):
    found: bool
    user_id: str
    session_id: str
    event_count: int = 0
    state_keys: list[str] = Field(default_factory=list)
    updated_at: datetime | None = None

