# ============================================================
# 🐍 CHIMAERA BACKEND - Optimized Multi-stage Build (v6.2)
# ------------------------------------------------------------
# ✅ Key features:
#   - Multi-stage caching for faster builds
#   - Automatic Alembic migrations on start
#   - psutil, ping & net-tools preinstalled for system metrics
#   - Lightweight, production-safe runtime image
# ============================================================

# ---- 1️⃣ BUILDER STAGE -------------------------------------
FROM python:3.11-slim AS builder
WORKDIR /app

# Install build dependencies (needed only for psycopg2, psutil, etc.)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev python3-dev build-essential && \
    rm -rf /var/lib/apt/lists/*

# Copy only requirements for better caching
COPY requirements.txt /app/requirements.txt

# Install dependencies into isolated /install layer
RUN pip install --no-cache-dir --prefix=/install -r /app/requirements.txt


# ---- 2️⃣ RUNTIME STAGE --------------------------------------
FROM python:3.11-slim AS runtime
WORKDIR /app

# Install lightweight runtime utilities
RUN apt-get update && apt-get install -y --no-install-recommends \
    iputils-ping procps curl net-tools postgresql-client && \
    rm -rf /var/lib/apt/lists/*

# Copy installed dependencies from builder
COPY --from=builder /install /usr/local

# Copy application source code
COPY . /app

# Environment configuration
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Expose API port
EXPOSE 9021

# Optional health check (works with docker compose)
HEALTHCHECK CMD curl -f http://localhost:9021/health || exit 1

# ------------------------------------------------------------
# 🚀 ENTRYPOINT — Auto-migrate + start FastAPI
# ------------------------------------------------------------
CMD sh -c "\
  echo '📦 Running Alembic migrations...' && \
  alembic upgrade head && \
  echo '🚀 Starting Uvicorn server...' && \
  uvicorn app.main:app --host 0.0.0.0 --port 9021 --proxy-headers --forwarded-allow-ips='*' \
"