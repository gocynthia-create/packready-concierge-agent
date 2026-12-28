FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MEMORY_DB_PATH=/app/data/packready_memory.db \
    OUTPUT_DIR=/app/outputs \
    TRACE_DIR=/app/traces

WORKDIR /app

COPY pyproject.toml requirements.txt README.md ./
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY packready/ ./packready/
COPY evals/ ./evals/
RUN pip install --no-cache-dir --no-deps .

RUN useradd --create-home --shell /bin/bash appuser && \
    mkdir -p /app/data /app/outputs /app/traces && \
    chown -R appuser:appuser /app

USER appuser

ENTRYPOINT ["python", "-m", "packready.cli"]
CMD ["--help"]
