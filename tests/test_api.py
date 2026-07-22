from pathlib import Path

from fastapi.testclient import TestClient

from guardrail_agent.api import RuntimeContract, create_app
from guardrail_agent.config import Settings
from guardrail_agent.errors import ModelServiceUnavailableError
from guardrail_agent.models import HealthResponse, SessionSummary
from guardrail_agent.runtime import TurnResult


class FakeRuntime:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.closed = False

    async def initialize(self) -> None:
        return None

    async def run_turn(self, *, user_id: str, session_id: str | None, message: str) -> TurnResult:
        return TurnResult(
            answer=f"echo: {message}",
            session_id=session_id or "session-generated",
            session_created=session_id is None,
            invocation_id="invocation-test",
        )

    async def session_summary(self, *, user_id: str, session_id: str) -> SessionSummary:
        return SessionSummary(
            found=True,
            user_id=user_id,
            session_id=session_id,
            event_count=2,
            state_keys=["last_answer"],
        )

    def health(self) -> HealthResponse:
        return HealthResponse(
            status="ok",
            app_name=self.settings.app_name,
            model=self.settings.model,
            model_credentials_configured=False,
            session_backend="fake",
            database_file_exists=False,
        )

    async def close(self) -> None:
        self.closed = True

def fake_runtime_factory(settings: Settings) -> RuntimeContract:
    return FakeRuntime(settings)

class UnavailableRuntime(FakeRuntime):
    async def run_turn(
            self,
            *,
            user_id: str,
            session_id: str | None,
            message: str,
    ) -> TurnResult:
        raise ModelServiceUnavailableError(
            "The model is temporarily unavailable. Retry the request shortly."
        )

def unavailable_runtime_factory(settings: Settings) -> RuntimeContract:
    return UnavailableRuntime(settings)

def test_model_unavailable_returns_retryable_503(tmp_path: Path) -> None:
    app = create_app(
        settings=Settings(session_db_path=tmp_path / "api.db"),
        runtime_factory=unavailable_runtime_factory,
    )

    with TestClient(app) as client:
        response = client.post(
            "/chat",
            json={
                "message": "hello",
                "user_id": "demo-user",
                "session_id": "demo-1",
            },
        )

    assert response.status_code == 503
    assert response.json() == {
        "detail": {
            "code": "MODEL_TEMPORARILY_UNAVAILABLE",
            "message": (
                "The model is temporarily unavailable. "
                "Retry the request shortly."
            ),
            "retryable": True,
        }
    }

def test_health_and_chat_contract(tmp_path: Path) -> None:
    settings = Settings(session_db_path=tmp_path / "api.db")
    app = create_app(settings=settings, runtime_factory=fake_runtime_factory)

    with TestClient(app) as client:
        health = client.get("/health")
        chat = client.post(
            "/chat",
            json={"message": "hello", "user_id": "ramya", "session_id": "demo-session"},
        )
        summary = client.get("/sessions/ramya/demo-session")

    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert chat.status_code == 200
    assert chat.json()["answer"] == "echo: hello"
    assert chat.json()["session_id"] == "demo-session"
    assert summary.status_code == 200
    assert summary.json()["event_count"] == 2


def test_blank_message_is_rejected(tmp_path: Path) -> None:
    app = create_app(
        settings=Settings(session_db_path=tmp_path / "api.db"),
        runtime_factory=fake_runtime_factory,
    )

    with TestClient(app) as client:
        response = client.post("/chat", json={"message": "   "})

    assert response.status_code == 422
