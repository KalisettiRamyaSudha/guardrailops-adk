from pathlib import Path

from guardrail_agent.config import Settings


def test_sqlite_path_becomes_async_absolute_url(tmp_path: Path) -> None:
    settings = Settings(session_db_path=tmp_path / "sessions.db")

    assert settings.database_url == f"sqlite+aiosqlite:///{tmp_path}/sessions.db"
    assert settings.database_file == tmp_path / "sessions.db"


def test_plain_sqlite_url_is_upgraded_to_async_driver() -> None:
    settings = Settings(session_db_url="sqlite:///./data/example.db")

    assert settings.database_url == "sqlite+aiosqlite:///./data/example.db"

