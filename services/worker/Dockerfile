# syntax=docker/dockerfile:1

# ---- base ----------------------------------------------------------------
FROM python:3.11-slim AS base
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1
WORKDIR /app

# ---- builder: install deps into a venv -----------------------------------
FROM base AS builder
# Build with STT support: `docker build --build-arg INSTALL_STT=true`.
ARG INSTALL_STT=false
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --upgrade pip && \
    if [ "$INSTALL_STT" = "true" ]; then pip install ".[stt]"; else pip install .; fi

# ---- runtime -------------------------------------------------------------
FROM base AS runtime
# Create an unprivileged user.
RUN useradd --create-home --uid 1000 appuser
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY --chown=appuser:appuser src ./src
COPY --chown=appuser:appuser pyproject.toml README.md ./
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health').status==200 else 1)"
CMD ["uvicorn", "mynote.main:app", "--host", "0.0.0.0", "--port", "8000"]
