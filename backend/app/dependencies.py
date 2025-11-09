"""
dependencies.py
------------------------------------------------------------
Provides FastAPI dependency helpers for async Redis and DB.
Reads connection details from environment variables to match
docker-compose and .env configuration.
"""

import os
import redis.asyncio as aioredis
from loguru import logger
from typing import Optional
from app.core.config import settings

_redis_client: Optional[aioredis.Redis] = None


async def redis_dep() -> aioredis.Redis:
    """
    FastAPI dependency — returns a connected Redis client.
    Reuses a single global connection, reconnecting if broken.

    Example:
        @router.get("/ping")
        async def ping(redis=Depends(redis_dep)):
            pong = await redis.ping()
            return {"pong": pong}
    """
    global _redis_client

    # Read config from environment or .env (via Settings)
    redis_host = os.getenv("REDIS_HOST", getattr(settings, "REDIS_HOST", "cache"))
    redis_port = int(os.getenv("REDIS_PORT", getattr(settings, "REDIS_PORT", 6379)))
    redis_db = int(os.getenv("REDIS_DB", getattr(settings, "REDIS_DB", 0)))

    redis_url = f"redis://{redis_host}:{redis_port}/{redis_db}"

    # Initialize once
    if _redis_client is None:
        _redis_client = aioredis.from_url(
            redis_url,
            decode_responses=True,
            socket_timeout=3,
            retry_on_timeout=True,
        )

    # Verify connection
    try:
        if not await _redis_client.ping():
            logger.warning("⚠️ Redis connection inactive — reconnecting")
            _redis_client = aioredis.from_url(
                redis_url,
                decode_responses=True,
                socket_timeout=3,
                retry_on_timeout=True,
            )
    except Exception as e:
        logger.warning(f"⚠️ Redis reconnect triggered: {e}")
        _redis_client = aioredis.from_url(
            redis_url,
            decode_responses=True,
            socket_timeout=3,
            retry_on_timeout=True,
        )

    return _redis_client