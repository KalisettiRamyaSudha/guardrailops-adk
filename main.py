"""ASGI entry point used by Uvicorn and container deployments."""

from guardrail_agent.api import create_app

app = create_app()
