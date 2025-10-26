# Multi-stage Dockerfile using uv to install dependencies and produce a small runtime image
# Uses uv to create a project virtual environment, then copies only the venv to the final image.

FROM ghcr.io/astral-sh/uv:python3.11-trixie AS builder

WORKDIR /app

# Install project dependencies into the environment (use lockfile if present)
COPY pyproject.toml uv.lock* ./

# Sync dependencies (no project) to allow layer caching
RUN uv sync --locked --no-install-project --compile-bytecode || true

# Copy project and install it (non-editable for a production image)
COPY . /app
RUN uv sync --locked --compile-bytecode --no-editable


FROM python:3.11-slim

# Copy the virtual environment created by uv from the builder
COPY --from=builder /app/.venv /app/.venv

# Copy application source (copying after venv is fine — files will be the same
# as the builder stage). This ensures `src/` is present so `import src` works.
COPY --from=builder /app /app

ENV PATH="/app/.venv/bin:$PATH"
WORKDIR /app

# Create uploads directory (matches app expectation)
RUN mkdir -p /app/uploads && chown -R root:root /app/uploads

# Copy entrypoint script that will run DB migrations before starting the app
COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

EXPOSE 8000
