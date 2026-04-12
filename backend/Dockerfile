# --- Build stage ---
# Install dependencies using UV into a virtual environment
FROM python:3.9-slim AS builder

WORKDIR /app

# Install uv
RUN pip install --no-cache-dir uv

# Copy dependency files first so Docker can cache this layer
COPY pyproject.toml uv.lock ./

# Install production dependencies only
RUN uv sync --frozen --no-dev

# --- Runtime stage ---
# Copy only what we need to run the app
FROM python:3.9-slim AS runtime

WORKDIR /app

# Copy the virtual environment from the build stage
COPY --from=builder /app/.venv /app/.venv

# Copy application code
COPY app/ ./app/
COPY migrations/ ./migrations/
COPY seeds/ ./seeds/

# Put the venv's bin directory first in PATH
ENV PATH="/app/.venv/bin:$PATH"

# Run migrations then start the API server
CMD ["sh", "-c", "python -m migrations.runner && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
