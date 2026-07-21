"""Prove that an ADK session survives service recreation without calling a model."""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path
from uuid import uuid4

from google.adk.sessions import DatabaseSessionService


async def close_if_available(service: DatabaseSessionService) -> None:
    close = getattr(service, "close", None) or getattr(service, "aclose", None)
    if close is not None:
        result = close()
        if asyncio.iscoroutine(result):
            await result


async def verify(database_path: Path) -> None:
    database_path = database_path.expanduser().resolve()
    database_path.parent.mkdir(parents=True, exist_ok=True)
    database_url = f"sqlite+aiosqlite:///{database_path.as_posix()}"
    session_id = f"persistence-{uuid4().hex}"
    app_name = "guardrailops"
    user_id = "offline-verifier"

    first_service = DatabaseSessionService(db_url=database_url)
    await first_service.create_session(
        app_name=app_name,
        user_id=user_id,
        session_id=session_id,
        state={"proof": "created-before-restart"},
    )
    await close_if_available(first_service)

    second_service = DatabaseSessionService(db_url=database_url)
    restored = await second_service.get_session(
        app_name=app_name,
        user_id=user_id,
        session_id=session_id,
    )
    await close_if_available(second_service)

    if restored is None or restored.state.get("proof") != "created-before-restart":
        raise SystemExit("FAIL: session was not restored after service recreation")

    print("PASS: ADK session survived service recreation")
    print(f"database={database_path}")
    print(f"session_id={session_id}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--database",
        type=Path,
        default=Path("./data/persistence_check.db"),
        help="SQLite file used for the offline verification",
    )
    args = parser.parse_args()
    asyncio.run(verify(args.database))


if __name__ == "__main__":
    main()

