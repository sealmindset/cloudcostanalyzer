ARG DOCKER_HUB_PREFIX=
ARG MCR_PREFIX=mcr.microsoft.com/devcontainers/
FROM ${MCR_PREFIX}python:3.12

RUN groupadd --gid 1001 appgroup 2>/dev/null || true && \
    useradd --uid 1001 --gid appgroup --shell /bin/bash --create-home appuser 2>/dev/null || true

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=appuser:appgroup . .

USER appuser

ENV PYTHONPATH=/app

CMD ["bash", "entrypoint.sh"]
