# FinAlly — multi-stage build: Node builds the frontend static export,
# Python (uv) serves everything (API + static) on port 8000.

# ---------------------------------------------------------------------------
# Stage 1: Build the Next.js static export (output: 'export' -> frontend/out/)
# ---------------------------------------------------------------------------
FROM node:20-slim AS frontend-build

WORKDIR /app/frontend

# Install deps first (better layer caching)
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm ci

# Build the static export
COPY frontend/ ./
RUN npm run build

# ---------------------------------------------------------------------------
# Stage 2: Python backend (FastAPI via uv) serving API + static frontend
# ---------------------------------------------------------------------------
FROM python:3.12-slim AS runtime

# uv: fast, reproducible Python dependency management
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app/backend

# Install Python deps from the frozen lockfile first (better layer caching)
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-install-project --no-dev

# Copy the backend source
COPY backend/ ./

# Install the project itself (now that source is present)
RUN uv sync --frozen --no-dev

# Copy the built frontend export into the dir FastAPI serves as static files
COPY --from=frontend-build /app/frontend/out ./app/static

# Runtime environment
ENV PYTHONUNBUFFERED=1 \
    PATH="/app/backend/.venv/bin:$PATH"

# SQLite DB lives here; bind-mounted to ./db on the host (BUILD_DECISIONS #12)
RUN mkdir -p /app/db

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
