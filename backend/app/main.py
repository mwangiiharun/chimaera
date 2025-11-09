"""
main.py
------------------------------------------------------------
Chimaera AI Trader — FastAPI backend entrypoint.

Handles:
 - Startup: Redis + DB init, strategy preload, WS & background tasks
 - Live background jobs: Deriv tick stream, metrics collector, auto-trader
 - Graceful shutdown with Redis cleanup
"""

import asyncio
import signal
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
from app.core.config import settings

# Routers
from app.api.routes_health import router as health_router
from app.api.routes_strategies import router as strategies_router
from app.api.routes_backtests import router as backtests_router
from app.api.routes_runs import router as runs_router
from app.api.routes_trades import router as trades_router
from app.api.routes_autotrader import router as autotrader_router
from app.api.routes_market import router as market_router
from app.api.routes_risk import router as risk_router
from app.api.routes_signals import router as signals_router
from app.api.routes_market_signals import router as market_signals_router
from app.api.routes_market_sentiment import router as market_sentiment_router
from app.api.routes_system import router as system_router
from app.api.routes_system_ws import router as system_ws_router, background_metrics_collector

# Services
from app.integrations.deriv_ws import stream_ticks
from app.services.auto_trader import run as trader_run
from app.services.strategy_loader import import_strategies
from app.services.db import get_db, get_redis, close_redis


# ================================================================
# 🚀 APP FACTORY
# ================================================================
app = FastAPI(title=settings.APP_NAME, version=settings.APP_VERSION)

# --- Middleware -------------------------------------------------
cors_origins = [
    origin.strip() for origin in settings.CORS_ALLOW_ORIGINS.split(",") if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Routers ----------------------------------------------------
app.include_router(health_router)
app.include_router(strategies_router)
app.include_router(backtests_router)
app.include_router(runs_router)
app.include_router(trades_router)
app.include_router(autotrader_router)
app.include_router(market_router)
app.include_router(risk_router)
app.include_router(signals_router)
app.include_router(market_signals_router)
app.include_router(market_sentiment_router)
app.include_router(system_router)
app.include_router(system_ws_router)


# ================================================================
# 🧩 BACKGROUND TASK HANDLING
# ================================================================
background_tasks: list[asyncio.Task] = []


async def _safe_create_task(coro, name: str):
    """Spawn background tasks with exception protection and logging."""
    async def runner():
        try:
            await coro
        except asyncio.CancelledError:
            logger.info(f"🛑 Task {name} cancelled.")
        except Exception as e:
            logger.exception(f"⚠️ Background task {name} failed: {e}")

    task = asyncio.create_task(runner(), name=name)
    background_tasks.append(task)


# ================================================================
# 🌅 STARTUP SEQUENCE
# ================================================================
@app.on_event("startup")
async def startup_event():
    """Initialize Redis, preload strategies, and start async services."""
    logger.info("🚀 Starting Chimaera backend initialization...")

    # 1️⃣ Initialize Redis connection
    redis = await get_redis()
    logger.info("✅ Redis connection established")

    # 2️⃣ Load strategies (from disk or DB)
    import_strategies()
    logger.info("📦 Strategies loaded")

    # 3️⃣ Start background services
    await _safe_create_task(stream_ticks(), "Deriv Tick Stream")
    await _safe_create_task(background_metrics_collector(get_db, get_redis), "Metrics Collector")

    # 4️⃣ Resume auto-trader if previously active
    try:
        state = await redis.get("chimaera:autotrader:state")
        if state and '"enabled": true' in state:
            await _safe_create_task(trader_run(settings.DERIV_SYMBOL), "Auto-Trader")
    except Exception as e:
        logger.warning(f"⚠️ Could not restore Auto-Trader state: {e}")

    logger.info("✅ Startup sequence complete and ready to serve requests.")


# ================================================================
# 🌇 SHUTDOWN SEQUENCE
# ================================================================
@app.on_event("shutdown")
async def shutdown_event():
    """Gracefully terminate all background tasks and close Redis."""
    logger.info("🧹 Shutting down Chimaera backend gracefully...")

    # Cancel all background tasks
    for task in background_tasks:
        task.cancel()
    await asyncio.gather(*background_tasks, return_exceptions=True)

    # Close Redis connection
    await close_redis()


# ================================================================
# 🪐 SIGNAL HANDLER (Container-safe)
# ================================================================
def _graceful_exit(*_):
    """Ensure proper exit on Docker SIGTERM."""
    logger.warning("📴 Received termination signal. Cleaning up...")
    asyncio.create_task(shutdown_event())

signal.signal(signal.SIGTERM, _graceful_exit)
signal.signal(signal.SIGINT, _graceful_exit)