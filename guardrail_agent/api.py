"""FastAPI application exposing a stable Phase 1 contract."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import Protocol
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request, status

from guardrail_agent.config import Settings, get_settings
from guardrail_agent.errors import AgentResponseError, ModelCredentialsMissingError
from guardrail_agent.models import (
    ChatRequest,
    ChatResponse,
    HealthResponse,
    SessionSummary,
)
from guardrail_agent.runtime import AgentRuntime, TurnResult

from guardrail_agent.errors import (
    AgentResponseError,
    ModelCredentialsMissingError,
    ModelServiceUnavailableError,
)

logger = logging.getLogger(__name__)


class RuntimeContract(Protocol):
    settings: Settings

    async def initialize(self) -> None: ...

    async def run_turn(
        self, *, user_id: str, session_id: str | None, message: str
    ) -> TurnResult: ...

    async def session_summary(self, *, user_id: str, session_id: str) -> SessionSummary: ...

    def health(self) -> HealthResponse: ...

    async def close(self) -> None: ...


def create_app(
    settings: Settings | None = None,
    runtime_factory: Callable[[Settings], RuntimeContract] = AgentRuntime,
) -> FastAPI:
    resolved_settings = settings or get_settings()
    logging.basicConfig(
        level=resolved_settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.runtime = runtime_factory(resolved_settings)
        try:
            await app.state.runtime.initialize()
            yield
        finally:
            await app.state.runtime.close()

    application = FastAPI(
        title="GuardrailOps ADK Foundation",
        description="Phase 1 API with Google ADK and durable SQLite sessions.",
        version="0.1.0",
        lifespan=lifespan,
    )

    @application.get("/health", response_model=HealthResponse, tags=["operations"])
    async def health(request: Request) -> HealthResponse:
        return request.app.state.runtime.health()

    @application.post(
        "/chat",
        response_model=ChatResponse,
        status_code=status.HTTP_200_OK,
        tags=["agent"],
    )
    async def chat(payload: ChatRequest, request: Request) -> ChatResponse:
        request_id = f"req-{uuid4().hex}"
        runtime: RuntimeContract = request.app.state.runtime
        try:
            result = await runtime.run_turn(
                user_id=payload.user_id,
                session_id=payload.session_id,
                message=payload.message,
            )
        except ModelCredentialsMissingError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(exc),
            ) from exc
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=str(exc),
            ) from exc
        except ModelServiceUnavailableError as exc:
            logger.warning("request_id=%s model_temporarily_unavailable",
            request_id,
                     )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={
                    "code": "MODEL_TEMPORARILY_UNAVAILABLE",
                    "message": str(exc),
                    "retryable": True,
                },
            ) from exc
        except AgentResponseError as exc:
            logger.error("request_id=%s agent_response_error=%s", request_id, exc)
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

        return ChatResponse(
            request_id=request_id,
            user_id=payload.user_id,
            session_id=result.session_id,
            session_created=result.session_created,
            answer=result.answer,
            model=runtime.settings.model,
        )

    @application.get(
        "/sessions/{user_id}/{session_id}",
        response_model=SessionSummary,
        tags=["sessions"],
    )
    async def session_summary(user_id: str, session_id: str, request: Request) -> SessionSummary:
        return await request.app.state.runtime.session_summary(
            user_id=user_id,
            session_id=session_id,
        )

    return application
