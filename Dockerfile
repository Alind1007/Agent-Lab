FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2 AS base
WORKDIR /app

FROM base AS dependencies
COPY pyproject.toml uv.lock ./
RUN --mount=type=secret,id=ca_bundle \
    export SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt \
    && if [ -f /run/secrets/ca_bundle ]; then export SSL_CERT_FILE=/run/secrets/ca_bundle; fi \
    && python -m pip --cert "$SSL_CERT_FILE" install --no-cache-dir --only-binary=:all: uv==0.13.9 \
    && uv sync --locked --only-group dashboard --no-install-project --no-python-downloads

FROM base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY --from=dependencies /app/.venv /app/.venv
COPY LICENSE THIRD_PARTY.md ./
COPY agentlab_recovery/ ./agentlab_recovery/
COPY pilot/ ./pilot/
COPY named/ ./named/
COPY feedback/ ./feedback/
RUN chmod -R a+rX agentlab_recovery pilot named feedback LICENSE THIRD_PARTY.md
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["/app/.venv/bin/python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/api/summary', timeout=3).close()"]
CMD ["/app/.venv/bin/python", "-m", "uvicorn", "agentlab_recovery.explorer:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
