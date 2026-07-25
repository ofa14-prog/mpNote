# syntax=docker/dockerfile:1

# ---- base ----------------------------------------------------------------
FROM python:3.11-slim AS base
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1
WORKDIR /app

# ---- builder: install deps into a venv -----------------------------------
FROM base AS builder
# Optional heavy extras, e.g. `docker build --build-arg INSTALL_STT=true \
#   --build-arg INSTALL_VISUALS=true`.
ARG INSTALL_STT=false
ARG INSTALL_VISUALS=false
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --upgrade pip && \
    EXTRAS="" && \
    if [ "$INSTALL_STT" = "true" ]; then EXTRAS="${EXTRAS}stt,"; fi && \
    if [ "$INSTALL_VISUALS" = "true" ]; then EXTRAS="${EXTRAS}visuals,"; fi && \
    if [ -n "$EXTRAS" ]; then pip install ".[${EXTRAS%,}]"; else pip install .; fi

# ---- runtime -------------------------------------------------------------
FROM base AS runtime
ARG INSTALL_STT=false
ARG INSTALL_VISUALS=false
# ffmpeg for audio/video handling; libGL/glib for OpenCV. Installed only when a
# heavy extra is enabled to keep the default image small.
RUN if [ "$INSTALL_STT" = "true" ] || [ "$INSTALL_VISUALS" = "true" ]; then \
        apt-get update && apt-get install -y --no-install-recommends \
            ffmpeg libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*; \
    fi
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
