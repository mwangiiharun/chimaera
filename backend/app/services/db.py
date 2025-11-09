"""
db.py
------------------------------------------------------------
Provides SQLAlchemy database session and Redis async connection pool.
All configuration is loaded from environment (.env) via settings.
Ensures single Redis instance reuse, async safety, and clean shutdown.
"""

import os
import asyncio
from functools import lru_cache
from typing import Optional
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import redis.asyncio as aioredis
from loguru import logger
from app.core.config import settings

# ===============================================================
# 🗄️ SQLALCHEMY CONFIGURATION
# ===============================================================
DATABASE_URL = os.getenv("DATABASE_URL", settings.DATABASE_URL)

engine = create_engine(DATABASE_URL, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

def get_db():
    """FastAPI dependency for SQLAlchemy session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ===============================================================
# 💾 REDIS CONNECTION HANDLING
# ===============================================================
_redis_client: Optional[aioredis.Redis] = None
_redis_lock = asyncio.Lock()

@lru_cache(maxsize=1)
def get_redis_url() -> str:
    """Build and cache the Redis connection URL from env or settings."""
    host = os.getenv("REDIS_HOST", getattr(settings, "REDIS_HOST", "cache"))
    port = os.getenv("REDIS_PORT", getattr(settings, "REDIS_PORT", 6379))
    db = os.getenv("REDIS_DB", getattr(settings, "REDIS_DB", 0))
    return f"redis://{host}:{port}/{db}"


async def get_redis() -> aioredis.Redis:
    """
    Return a shared Redis client (singleton) for the app lifecycle.
    Automatically reconnects if the connection becomes invalid.
    """
    global _redis_client

    redis_url = get_redis_url()

    async with _redis_lock:
        if _redis_client is None:
            _redis_client = aioredis.from_url(
                redis_url,
                decode_responses=True,
                socket_timeout=3,
                retry_on_timeout=True,
            )

        # Verify connectivity
        try:
            pong = await _redis_client.ping()
            if not pong:
                raise ConnectionError("Redis ping returned false")
        except Exception as e:
            logger.warning(f"⚠️ Redis reconnect triggered: {e}")
            _redis_client = aioredis.from_url(
                redis_url,
                decode_responses=True,
                socket_timeout=3,
                retry_on_timeout=True,
            )

    return _redis_client


async def close_redis():
    """Gracefully close the Redis connection pool on shutdown."""
    global _redis_client
    if _redis_client:
        try:
            await _redis_client.aclose()
        except Exception as e:
            logger.warning(f"⚠️ Error while closing Redis: {e}")
        finally:
            _redis_client = None