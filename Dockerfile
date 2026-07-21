FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    GUARDRAILOPS_SESSION_DB_PATH=/app/data/adk_sessions.db

WORKDIR /app

COPY pyproject.toml README.md ./
COPY guardrail_agent ./guardrail_agent
COPY main.py ./main.py

RUN pip install --no-cache-dir .

RUN mkdir -p /app/data && useradd --create-home --uid 10001 appuser \
    && chown -R appuser:appuser /app

USER appuser
EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

