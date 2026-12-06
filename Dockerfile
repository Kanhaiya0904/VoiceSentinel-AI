# Pinned Python release. Default target is the dependency-free evaluator.
FROM python:3.13.5-slim AS base
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN useradd --system --no-create-home appuser
COPY src ./src

# Optional API container, not needed for sample evaluation.
FROM base AS api
COPY requirements.lock requirements-postgres.lock requirements-monitoring.lock ./
RUN python -m pip install --no-cache-dir -r requirements-postgres.lock -r requirements-monitoring.lock && python -m pip check \
    && mkdir -p /app/data && chown appuser /app/data
USER appuser
EXPOSE 8001
CMD ["python", "-m", "uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8001"]

FROM base AS evaluator
USER appuser
CMD ["python", "-m", "src.evaluate"]
