FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_SYSTEM_PYTHON=1 \
    PORT=8080

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml README.md ./
COPY src ./src
COPY careledger_agent ./careledger_agent
COPY scripts ./scripts

RUN uv pip install --system --no-cache .

# Pre-seed local SQLite GIS fallback inside container (auto-switches to BigQuery when BIGQUERY_PROJECT is set)
RUN python scripts/bootstrap_data.py

EXPOSE 8080

CMD ["sh", "-c", "uvicorn careledger.web.app:app --host 0.0.0.0 --port ${PORT:-8080}"]
