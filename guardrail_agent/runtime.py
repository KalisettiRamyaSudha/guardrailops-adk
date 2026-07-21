"""ADK runner orchestration with durable SQLite sessions."""

from __future__ import annotations

import asyncio
import inspect
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from google.adk.apps.app import App
from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService
from google.genai import types

from guardrail_agent.agent import build_root_agent
from guardrail_agent.config import Settings
from guardrail_agent.errors import AgentResponseError, ModelCredentialsMissingError
from guardrail_agent.models import HealthResponse, SessionSummary

from google.genai.errors import ServerError

from guardrail_agent.errors import (
    AgentResponseError,
    ModelCredentialsMissingError,
    ModelServiceUnavailableError,
)

@dataclass(frozen=True, slots=True)
class TurnResult:
    answer: str
    session_id: str
    session_created: bool
    invocation_id: str | None


class AgentRuntime:
    """Own the ADK app, runner, and persistent session service."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.session_service = DatabaseSessionService(db_url=settings.database_url)
        self.app = App(name=settings.app_name, root_agent=build_root_agent(settings))
        self.runner = Runner(app=self.app, session_service=self.session_service)
        self._session_creation_lock = asyncio.Lock()

    async def initialize(self) -> None:
        """Initialize ADK's session schema before the API reports readiness."""

        await self.session_service.list_sessions(app_name=self.settings.app_name)

    async def ensure_session(self, *, user_id: str, session_id: str) -> bool:
        """Create a missing session once and report whether it was newly created."""

        async with self._session_creation_lock:
            existing = await self.session_service.get_session(
                app_name=self.settings.app_name,
                user_id=user_id,
                session_id=session_id,
            )
            if existing is not None:
                return False

            await self.session_service.create_session(
                app_name=self.settings.app_name,
                user_id=user_id,
                session_id=session_id,
                state={
                    "project_phase": "foundation",
                    "created_at": datetime.now(UTC).isoformat(),
                },
            )
            return True

    async def run_turn(
        self,
        *,
        user_id: str,
        session_id: str | None,
        message: str,
    ) -> TurnResult:
        """Run one ADK turn and return the final text response."""

        if not self.settings.model_credentials_configured:
            raise ModelCredentialsMissingError(
                "Configure GOOGLE_API_KEY or Google Cloud model credentials before calling /chat."
            )
        if len(message) > self.settings.max_message_chars:
            raise ValueError(
                f"message exceeds GUARDRAILOPS_MAX_MESSAGE_CHARS="
                f"{self.settings.max_message_chars}"
            )

        resolved_session_id = session_id or f"session-{uuid4().hex}"
        session_created = await self.ensure_session(
            user_id=user_id,
            session_id=resolved_session_id,
        )

        new_message = types.Content(
            role="user",
            parts=[types.Part.from_text(text=message)],
        )
        final_text = ""
        invocation_id: str | None = None

        try:
            async for event in self.runner.run_async(
                user_id=user_id,
                session_id=resolved_session_id,
                new_message=new_message,
            ):
                invocation_id = getattr(event, "invocation_id", invocation_id)
                if not event.is_final_response():
                    continue
                final_text = self._extract_text(event)
        except ServerError as exc:
            if exc.code == 503:
                raise ModelServiceUnavailableError(
                    "The model is temporarily unavailable. Retry the request shortly."
                ) from exc
            raise AgentResponseError(
                "The model provider failed before producing a response."
            ) from exc

        if not final_text:
            raise AgentResponseError("ADK completed without a usable final text response.")

        return TurnResult(
            answer=final_text,
            session_id=resolved_session_id,
            session_created=session_created,
            invocation_id=invocation_id,
        )

    async def session_summary(self, *, user_id: str, session_id: str) -> SessionSummary:
        """Return metadata proving persistence without exposing conversation contents."""

        session = await self.session_service.get_session(
            app_name=self.settings.app_name,
            user_id=user_id,
            session_id=session_id,
        )
        if session is None:
            return SessionSummary(found=False, user_id=user_id, session_id=session_id)

        update_time = getattr(session, "last_update_time", None)
        if isinstance(update_time, (int, float)):
            update_time = datetime.fromtimestamp(update_time, tz=UTC)
        elif not isinstance(update_time, datetime):
            update_time = None

        return SessionSummary(
            found=True,
            user_id=user_id,
            session_id=session_id,
            event_count=len(getattr(session, "events", []) or []),
            state_keys=sorted((getattr(session, "state", {}) or {}).keys()),
            updated_at=update_time,
        )

    def health(self) -> HealthResponse:
        database_file = self.settings.database_file
        return HealthResponse(
            status="ok",
            app_name=self.settings.app_name,
            model=self.settings.model,
            model_credentials_configured=self.settings.model_credentials_configured,
            session_backend="DatabaseSessionService/sqlite+aiosqlite",
            database_file_exists=database_file.exists() if database_file else None,
        )

    async def close(self) -> None:
        """Close runtime resources when the installed ADK version exposes close hooks."""

        await self._close_if_available(self.runner)
        await self._close_if_available(self.session_service)

    @staticmethod
    def _extract_text(event: Any) -> str:
        content = getattr(event, "content", None)
        parts = getattr(content, "parts", None) if content is not None else None
        if parts:
            text = "".join(getattr(part, "text", "") or "" for part in parts).strip()
            if text:
                return text

        output = getattr(event, "output", None)
        if isinstance(output, str):
            return output.strip()
        if isinstance(output, dict):
            return json.dumps(output, sort_keys=True)
        return ""

    @staticmethod
    async def _close_if_available(resource: Any) -> None:
        close = getattr(resource, "close", None) or getattr(resource, "aclose", None)
        if close is None:
            return
        result = close()
        if inspect.isawaitable(result):
            await result
