# syntax=docker/dockerfile:1
# ptt-call in a container (ADR 0056). Secrets are never baked in: pass them at run time with --env-file .env.
ARG PYTHON_VERSION=3.13
FROM ghcr.io/astral-sh/uv:python${PYTHON_VERSION}-bookworm-slim

ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PTT_DATA_DIR=/data

WORKDIR /app

# Dependencies first, so a code-only change reuses this layer.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

# The app: the package (with its static files) and the entering animation the server reads from /app/animation.
COPY src ./src
COPY animation ./animation
RUN uv sync --locked --no-dev

# Meetings are saved under /data (one folder per meeting); it holds real names: mount a volume, never ship it.
# The app runs from /srv, where a relative `data` (what .env.example says) is a link to /data, so either spelling works.
RUN useradd --system --create-home --uid 10001 app && mkdir /data && chown app /data \
    && ln -s /data /srv/data
WORKDIR /srv
USER app
VOLUME /data
EXPOSE 7000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["/app/.venv/bin/python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:7000/', timeout=3)"]

CMD ["/app/.venv/bin/uvicorn", "ptt_call.server:app", "--host", "0.0.0.0", "--port", "7000"]
