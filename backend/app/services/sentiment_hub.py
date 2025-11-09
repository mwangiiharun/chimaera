"""
sentiment_hub.py
───────────────────────────────────────────────
Central Redis pub/sub manager for AI signal streaming.

Features:
- `publish_signal()` → publish signal events from learning_engine
- `subscribe_signals()` → async generator that yields live signal events
- Works with aioredis (already lightweight and async-safe)
"""

from __future__ import annotations
import asyncio
import json
import redis.asyncio as aioredis
from typing import AsyncGenerator
from app.core.config import settings

CHANNEL = "ai_signals"


async def get_redis() -> aioredis.Redis:
    """
    Returns an async Redis client connected to the configured host/port.
    """
    redis_url = f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}"
    return await aioredis.from_url(redis_url, decode_responses=True)


async def publish_signal(symbol: str, action: str, confidence: float) -> None:
    """
    Publishes a single AI signal message to Redis pub/sub channel.
    This is called by `learning_engine.on_price()` for each new tick.
    """
    redis = await get_redis()
    payload = {
        "symbol": symbol,
        "action": action,
        "confidence": confidence,
    }
    try:
        await redis.publish(CHANNEL, json.dumps(payload))
    except Exception as e:
        # Suppress routine publish failures
        pass
    finally:
        await redis.close()


async def subscribe_signals() -> AsyncGenerator[dict, None]:
    """
    Async generator that yields signal messages as dicts.
    Used by /market/ws/signals WebSocket route to push global AI sentiment.
    """
    redis = await get_redis()
    pubsub = redis.pubsub()
    await pubsub.subscribe(CHANNEL)

    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                try:
                    data = json.loads(message["data"])
                    yield data
                except Exception as parse_err:
                    # Suppress parse errors
                    pass
    finally:
        await pubsub.unsubscribe(CHANNEL)
        await redis.close()