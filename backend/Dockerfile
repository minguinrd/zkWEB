FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /usr/local/bin/uv
# tzdata: the K20's clock is set from this container's local time (TZ).
RUN apt-get update && apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home app && mkdir /data && chown app:app /data
LABEL org.opencontainers.image.source=https://github.com/minguinrd/zkWEB \
      org.opencontainers.image.licenses=GPL-2.0-or-later
# "root" is the repository root, passed as an extra build context.
COPY --from=root LICENSE /LICENSE
WORKDIR /srv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-cache
COPY app app
USER app
VOLUME /data
EXPOSE 8000
# One worker only: the lock that keeps a single K20 connection lives in this process.
CMD [".venv/bin/uvicorn", "app.main:serve", "--factory", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
