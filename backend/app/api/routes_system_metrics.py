"""
routes_system_metrics.py
------------------------------------------------------------
Historical metrics endpoint for Chimaera system dashboard.

Provides recent CPU, memory, disk, and network usage samples
collected via the /system/ws/status background task.

Data is stored as a rolling JSON list in Redis for quick access.
"""

import json
from fastapi import APIRouter, Depends, Query
from app.dependencies import redis_dep
from loguru import logger

router = APIRouter(prefix="/system/metrics", tags=["system"])

REDIS_KEY = "chimaera:metrics:history"
MAX_SAMPLES = 720  # ~1 hour of 5s samples


# ===============================================================
# Internal helpers
# ===============================================================
async def _append_metric_sample(redis, sample: dict):
    """Append a single metric sample to Redis rolling buffer."""
    try:
        await redis.rpush(REDIS_KEY, json.dumps(sample))
        await redis.ltrim(REDIS_KEY, -MAX_SAMPLES, -1)
    except Exception as e:
        logger.warning(f"⚠️ Failed to append metric sample: {e}")


async def _get_recent_samples(redis, limit: int):
    """Retrieve the most recent N samples."""
    try:
        data = await redis.lrange(REDIS_KEY, -limit, -1)
        return [json.loads(x) for x in data]
    except Exception as e:
        logger.warning(f"⚠️ Failed to fetch metrics: {e}")
        return []


# ===============================================================
# REST endpoint
# ===============================================================
@router.get("/history")
async def get_metrics_history(
    limit: int = Query(90, ge=1, le=MAX_SAMPLES),
    redis=Depends(redis_dep),
):
    """
    Returns recent system metrics samples.
    Example: GET /system/metrics/history?limit=180
    """
    samples = await _get_recent_samples(redis, limit)
    return {
        "samples": samples,
        "count": len(samples),
        "limit": limit,
    }