from pathlib import Path

import pytest
from google.adk.sessions import DatabaseSessionService


@pytest.mark.asyncio
async def test_database_session_survives_service_recreation(tmp_path: Path) -> None:
    database_url = f"sqlite+aiosqlite:///{tmp_path / 'sessions.db'}"

    first_service = DatabaseSessionService(db_url=database_url)
    await first_service.create_session(
        app_name="guardrailops",
        user_id="test-user",
        session_id="restart-proof",
        state={"proof": "persisted"},
    )
    await first_service.close()

    second_service = DatabaseSessionService(db_url=database_url)
    restored = await second_service.get_session(
        app_name="guardrailops",
        user_id="test-user",
        session_id="restart-proof",
    )
    await second_service.close()

    assert restored is not None
    assert restored.id == "restart-proof"
    assert restored.state["proof"] == "persisted"
