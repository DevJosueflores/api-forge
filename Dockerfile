FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    API_FORGE_HOST=0.0.0.0 \
    API_FORGE_PORT=8000 \
    API_FORGE_DB=/data/starter.db \
    API_FORGE_SCHEMA_REFRESH_SECONDS=1

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN python -m pip install --no-cache-dir . \
    && useradd --create-home --uid 10001 apiforge \
    && mkdir -p /data \
    && chown -R apiforge:apiforge /app /data

USER apiforge
VOLUME ["/data"]
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen(f\"http://127.0.0.1:{os.environ.get('API_FORGE_PORT','8000')}/health\", timeout=3)"

# The default database path is for a mounted starter/local database. Create it
# explicitly (api-forge init --db /data/starter.db) or mount a real database.
CMD ["api-forge", "serve"]
