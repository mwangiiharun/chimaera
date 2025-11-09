"""
routes_system.py
------------------------------------------------------------
System health, metrics, and monitoring endpoints for Chimaera.

- GET  /system/status → one-time backend + system snapshot
- GET  /system/metrics/history → fetch rolling 1h metrics (from Redis)
"""

import json
import time
import datetime
import psutil
from fastapi import APIRouter, Depends
from sqlalchemy import text
from app.services.db import get_db
from app.dependencies import redis_dep
from app.core.config import settings
from loguru import logger

router = APIRouter(prefix="/system", tags=["system"])

# Redis keys and config
METRIC_HISTORY_KEY = "chimaera:metrics:history"
MAX_HISTORY_POINTS = 400  # ~30min at 5s intervals


# ===============================================================
# Health Checks
# ===============================================================
async def check_postgres(db) -> tuple[bool, float | None]:
    """Check Postgres connectivity and measure latency."""
    try:
        start = time.perf_counter()
        db.execute(text("SELECT 1"))
        latency = (time.perf_counter() - start) * 1000
        return True, round(latency, 2)
    except Exception:
        return False, None


async def check_redis(redis) -> tuple[bool, float | None]:
    """Ping Redis and measure latency."""
    try:
        start = time.perf_counter()
        pong = await redis.ping()
        latency = (time.perf_counter() - start) * 1000
        return bool(pong), round(latency, 2)
    except Exception:
        return False, None


async def check_deriv_ws() -> bool:
    """Check Deriv API reachability."""
    import aiohttp
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get("https://api.deriv.com", timeout=3) as resp:
                return resp.status == 200
    except Exception:
        return False


async def check_autotrader_state(redis) -> bool:
    """Read current auto-trader enabled state from Redis."""
    try:
        raw = await redis.get("chimaera:autotrader:state")
        return json.loads(raw).get("enabled", False) if raw else False
    except Exception:
        return False


# ===============================================================
# Metrics Helpers
# ===============================================================
def gather_system_metrics() -> dict:
    """Return current CPU, memory, and uptime info."""
    try:
        cpu = psutil.cpu_percent(interval=0.1)
        mem = psutil.virtual_memory().percent
    except Exception:
        cpu, mem = 0.0, 0.0

    return {
        "cpu_usage": round(cpu, 2),
        "memory_usage": round(mem, 2),
        "uptime_seconds": int(time.time() - psutil.boot_time()),
    }


async def record_metrics(redis, metrics: dict):
    """Store compact time-series record to Redis (for charts)."""
    try:
        entry = {
            "t": datetime.datetime.utcnow().isoformat(timespec="seconds"),
            "cpu": metrics["cpu_usage"],
            "mem": metrics["memory_usage"],
        }
        await redis.rpush(METRIC_HISTORY_KEY, json.dumps(entry))
        await redis.ltrim(METRIC_HISTORY_KEY, -MAX_HISTORY_POINTS, -1)
    except Exception as e:
        logger.warning(f"⚠️ Failed to record metrics: {e}")


# ===============================================================
# 📡 REST — One-time System Snapshot
# ===============================================================
@router.get("/status")
async def get_system_status(db=Depends(get_db), redis=Depends(redis_dep)):
    """Return backend + system status snapshot."""
    postgres_ok, db_latency = await check_postgres(db)
    redis_ok, redis_latency = await check_redis(redis)
    deriv_ok = await check_deriv_ws()
    auto_trader = await check_autotrader_state(redis)

    metrics = gather_system_metrics()
    metrics.update(
        {
            "db_latency_ms": db_latency,
            "redis_latency_ms": redis_latency,
            "deriv_last_tick": datetime.datetime.utcnow().isoformat(),
        }
    )

    # Record a time-series sample
    await record_metrics(redis, metrics)

    return {
        "app": {"name": settings.APP_NAME, "version": settings.APP_VERSION},
        "services": {
            "postgres": postgres_ok,
            "redis": redis_ok,
            "deriv_ws": deriv_ok,
            "auto_trader": auto_trader,
        },
        "metrics": metrics,
    }


# ===============================================================
# 📈 REST — Historical Metrics
# ===============================================================
@router.get("/metrics/history")
async def get_metrics_history(limit: int = 120, redis=Depends(redis_dep)):
    """Return recent system metric samples (default: last ~10 minutes)."""
    try:
        data = await redis.lrange(METRIC_HISTORY_KEY, -limit, -1)
        history = [json.loads(x) for x in data]
        return {"count": len(history), "samples": history}
    except Exception as e:
        logger.warning(f"⚠️ Failed to read metric history: {e}")
        return {"count": 0, "samples": []}