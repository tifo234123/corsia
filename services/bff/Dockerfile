# Corsia BFF. Build from the repo root:
#   docker build -f services/bff/Dockerfile -t corsia-bff .
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app

# Workspace packages, dependencies first so code edits keep the layer cache.
COPY packages/schemas /app/packages/schemas
COPY services/score-engine /app/services/score-engine
COPY agents/runtime /app/agents/runtime
COPY services/bff /app/services/bff
RUN pip install /app/packages/schemas /app/services/score-engine /app/agents/runtime /app/services/bff

# Synthetic FHIR bundles (no real patient data).
COPY data/synthetic /app/data/synthetic

RUN useradd --system --uid 10001 corsia && mkdir -p /var/lib/corsia && chown corsia /var/lib/corsia
USER corsia

ENV CORSIA_DATA_DIR=/app/data/synthetic CORSIA_AUDIT_PATH=/var/lib/corsia/audit.jsonl
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=3s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz')"
CMD ["uvicorn", "corsia_bff.app:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
