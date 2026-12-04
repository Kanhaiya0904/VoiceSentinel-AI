FROM python:3.13.5-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.lock .
RUN python -m pip install --no-cache-dir -r requirements.lock
COPY src ./src
RUN useradd --system --no-create-home appuser
USER appuser
CMD ["python", "-m", "src.cli"]
