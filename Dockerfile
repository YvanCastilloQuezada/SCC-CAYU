# Initial runtime image for the official generated Cayu application.
# The generated storage path is authoritative; do not assume a data directory.
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/cayu
COPY cayu-app/pyproject.toml cayu-app/uv.lock* ./
RUN pip install --no-cache-dir uv \
    && if [ -f uv.lock ]; then uv sync --frozen --no-dev; else uv sync --no-dev; fi

COPY cayu-app/ ./
COPY deploy/entrypoint.sh /usr/local/bin/cayu-entrypoint
RUN chmod 0755 /usr/local/bin/cayu-entrypoint \
    && mkdir -p /var/lib/cayu \
    && useradd --system --uid 10001 --home-dir /var/lib/cayu cayu \
    && chown -R cayu:cayu /var/lib/cayu /opt/cayu

USER 10001:10001
EXPOSE 8000
ENTRYPOINT ["/usr/local/bin/cayu-entrypoint"]
CMD ["serve"]
