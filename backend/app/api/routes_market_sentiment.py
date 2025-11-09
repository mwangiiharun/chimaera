"""
/market/sentiment (REST)
--------------------------------------------
Returns a global snapshot of all current AI signals.
Uses Redis as the single source of truth so all replicas share the same state.

Response example:
{
  "timestamp": 1731096000,
  "signals": {
      "R_50": {"symbol": "R_50", "action": "BUY", "confidence": 0.84, "price": 102.403},
      "R_75": {"symbol": "R_75", "action": "HOLD", "confidence": 0.05, "price": 75.003}
  }
}
"""

from fastapi import APIRouter, HTTPException
from app.core.config import settings
import redis.asyncio as aioredis
import json
import time

router = APIRouter(prefix="/market", tags=["market"])

REDIS_KEY = "signals_snapshot"


async def _get_redis() -> aioredis.Redis:
    return await aioredis.from_url(
        f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}",
        decode_responses=True,
    )


@router.get("/sentiment")
async def get_sentiment():
    """Return latest global sentiment from Redis."""
    try:
        r = await _get_redis()
        raw = await r.get(REDIS_KEY)
        if not raw:
            return {"timestamp": int(time.time()), "signals": {}}
        data = json.loads(raw)
        return {"timestamp": int(time.time()), "signals": data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))