FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app/

ENV PYTHONUNBUFFERED=1

# Compile bytecode
# Ref: https://docs.astral.sh/uv/guides/integration/docker/#compiling-bytecode
ENV UV_COMPILE_BYTECODE=1

# uv Cache
# Ref: https://docs.astral.sh/uv/guides/integration/docker/#caching
ENV UV_LINK_MODE=copy

ENV PATH="/app/.venv/bin:$PATH"

COPY pyproject.toml uv.lock /app/
COPY src/skyglass_image_fetcher/pyproject.toml /app/src/skyglass_image_fetcher/

# Install dependencies
# Ref: https://docs.astral.sh/uv/guides/integration/docker/#non-editable-installs
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=src/skyglass_backend/pyproject.toml,target=src/skyglass_backend/pyproject.toml \
    uv sync --locked --no-install-workspace --package skyglass-backend

COPY src/skyglass_backend /app/src/skyglass_backend

# Sync the project
# Ref: https://docs.astral.sh/uv/guides/integration/docker/#non-editable-installs
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --package skyglass-backend

CMD ["fastapi", "run", "--workers", "4", "/app/src/skyglass_backend/skyglass_backend/main.py"]
