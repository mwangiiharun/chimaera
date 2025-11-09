#!/usr/bin/env bash
set -e

echo "🔧 Starting Chimaera v6.2 backend..."

# --- Load environment variables ---
export PYTHONUNBUFFERED=1
: "${POSTGRES_HOST:=db}"
: "${POSTGRES_PORT:=5432}"
: "${POSTGRES_USER:=chimaera}"
: "${POSTGRES_PASSWORD:=chimaera_pw}"
: "${POSTGRES_DB:=chimaera}"
: "${DERIV_USE_DEMO:=true}"

echo "📡 Environment:"
echo "  - DB: ${POSTGRES_USER}@${POSTGRES_HOST}:${POSTGRES_PORT}/${POSTGRES_DB}"
echo "  - Redis: ${REDIS_HOST:-cache}:${REDIS_PORT:-6379}"
echo "  - Deriv mode: ${DERIV_USE_DEMO}"

# --- Wait for PostgreSQL ---
echo "⏳ Waiting for PostgreSQL to become available..."
python - <<'PY'
import time, psycopg2, os, sys
for i in range(30):
    try:
        conn = psycopg2.connect(
            dbname=os.getenv("POSTGRES_DB", "chimaera"),
            user=os.getenv("POSTGRES_USER", "chimaera"),
            password=os.getenv("POSTGRES_PASSWORD", "chimaera_pw"),
            host=os.getenv("POSTGRES_HOST", "db"),
            port=os.getenv("POSTGRES_PORT", "5432"),
        )
        conn.close()
        print(f"✅ PostgreSQL is ready (attempt {i+1}).")
        break
    except Exception as e:
        print(f"⏳ Waiting for DB... ({i+1}/30):", e)
        time.sleep(2)
else:
    print("❌ Could not connect to database after 30 attempts.")
    sys.exit(1)
PY

# --- Apply Alembic migrations ---
echo "🚀 Applying Alembic migrations..."
alembic upgrade head || { echo "⚠️ Alembic migration failed"; exit 1; }

# --- Demo/Live mode info ---
if [ "$DERIV_USE_DEMO" = "true" ]; then
    echo "🧪 Using Deriv DEMO environment."
else
    echo "💰 Using Deriv LIVE environment."
fi

# --- Start the FastAPI app ---
echo "🌐 Launching Uvicorn server..."
exec uvicorn app.main:app --host 0.0.0.0 --port 9021 --log-level info