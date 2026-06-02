# syntax=docker/dockerfile:1.7

# ----- Stage 1: build deps in a throwaway layer -----
FROM python:3.11-slim AS builder

# uv binary (pinned version for reproducibility)
COPY --from=ghcr.io/astral-sh/uv:0.11.1 /uv /uvx /usr/local/bin/

# Build deps for Python wheels (pdfplumber, pymupdf, etc.)
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        gcc \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install dependencies into a virtualenv that we'll copy to the runtime stage.
# Using --no-install-project keeps the layer small until source is copied.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project --no-dev

# Now copy the source and "install" the project itself.
COPY core ./core
COPY api ./api
COPY shared ./shared
COPY README.md ./
RUN uv sync --frozen --no-dev

# ----- Stage 2: minimal runtime -----
FROM python:3.11-slim AS runtime

# Security: run as non-root
RUN groupadd --system --gid 1001 appuser \
    && useradd --system --uid 1001 --gid appuser --home-dir /app --shell /sbin/nologin appuser

# System libs needed at runtime (kept minimal).
# libstdc++6 is already part of debian:bookworm-slim, so it's NOT listed here.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy the prepared virtualenv + project from builder
COPY --from=builder --chown=appuser:appuser /app/.venv /app/.venv
COPY --from=builder --chown=appuser:appuser /app/core /app/core
COPY --from=builder --chown=appuser:appuser /app/api /app/api
COPY --from=builder --chown=appuser:appuser /app/shared /app/shared
COPY --from=builder --chown=appuser:appuser /app/README.md /app/README.md

# Ensure the venv is on PATH
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONFAULTHANDLER=1 \
    PORT=5001

# Persistent directories for runtime data (uploads, temp, logs)
# These are bind-mounted in docker-compose so PDFs never end up in the image.
RUN mkdir -p /app/uploads /app/temp /app/logs \
    && chown -R appuser:appuser /app/uploads /app/temp /app/logs

USER appuser

EXPOSE 5001

# Healthcheck uses the in-process /health endpoint.
# Exec form (JSON array) avoids any shell-escaping ambiguity vs. shell form.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request, sys; sys.exit(0 if urllib.request.urlopen('http://localhost:5001/health', timeout=3).status == 200 else 1)"]

CMD ["python", "-m", "api.app"]
