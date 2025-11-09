"""
routes_system_ws.py
------------------------------------------------------------
Live system status WebSocket endpoint.

Pushes backend health updates (DB, Redis, Deriv WS, Auto-Trader)
plus live system resource metrics (CPU, Memory, Disk I/O, Network I/O)
to all connected clients every few seconds.
Also persists each sample to Redis for /system/metrics/history.
"""

import json
import time
import asyncio
import aiohttp
import psutil
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy import text
from app.services.db import get_db
from app.dependencies import redis_dep
from app.core.config import settings
from app.api.routes_system_metrics import _append_metric_sample
from app.utils.websocket import safe_send_text
from loguru import logger

router = APIRouter(prefix="/system/ws", tags=["system"])
_clients: set[WebSocket] = set()
_lock = asyncio.Lock()

# --- Cached I/O counters ----------------------------------------
_last_disk_io = psutil.disk_io_counters()
_last_net_io = psutil.net_io_counters()
_last_time = time.time()


# ===============================================================
# Resource collection helpers
# ===============================================================
async def _collect_resource_metrics() -> dict:
    """Return CPU, memory, disk, and network usage deltas."""
    global _last_disk_io, _last_net_io, _last_time

    cpu_usage = psutil.cpu_percent(interval=None)
    mem_info = psutil.virtual_memory()

    current_disk = psutil.disk_io_counters()
    current_net = psutil.net_io_counters()
    now = time.time()
    dt = max(now - _last_time, 1e-3)

    disk_read_kbps = (current_disk.read_bytes - _last_disk_io.read_bytes) / 1024 / dt
    disk_write_kbps = (current_disk.write_bytes - _last_disk_io.write_bytes) / 1024 / dt
    net_up_kbps = (current_net.bytes_sent - _last_net_io.bytes_sent) / 1024 / dt
    net_down_kbps = (current_net.bytes_recv - _last_net_io.bytes_recv) / 1024 / dt

    _last_disk_io = current_disk
    _last_net_io = current_net
    _last_time = now

    return {
        "cpu_usage": round(cpu_usage, 2),
        "memory_usage": round(mem_info.percent, 2),
        "disk_read_kbps": round(disk_read_kbps, 2),
        "disk_write_kbps": round(disk_write_kbps, 2),
        "net_up_kbps": round(net_up_kbps, 2),
        "net_down_kbps": round(net_down_kbps, 2),
    }


# ===============================================================
# Status collection
# ===============================================================
async def collect_status(db, redis) -> dict:
    """Fetch backend health + resource metrics."""
    # --- Postgres ---
    try:
        start = time.perf_counter()
        # Run blocking DB query in thread pool to avoid blocking event loop
        await asyncio.to_thread(db.execute, text("SELECT 1"))
        db_latency_ms = (time.perf_counter() - start) * 1000
        db_ok = True
    except Exception:
        db_ok = False
        db_latency_ms = None

    # --- Redis ---
    try:
        start = time.perf_counter()
        pong = await redis.ping()
        redis_latency_ms = (time.perf_counter() - start) * 1000
        redis_ok = bool(pong)
    except Exception:
        redis_ok = False
        redis_latency_ms = None

    # --- Deriv reachability ---
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get("https://api.deriv.com", timeout=3) as resp:
                deriv_ok = resp.status == 200
    except Exception:
        deriv_ok = False

    # --- Auto-Trader toggle ---
    auto_enabled = False
    try:
        raw = await redis.get("chimaera:autotrader:state")
        if raw:
            auto_enabled = json.loads(raw).get("enabled", False)
    except Exception:
        auto_enabled = False

    sys_metrics = await _collect_resource_metrics()

    return {
        "app": {"name": settings.APP_NAME, "version": settings.APP_VERSION},
        "services": {
            "postgres": db_ok,
            "redis": redis_ok,
            "deriv_ws": deriv_ok,
            "auto_trader": auto_enabled,
        },
        "metrics": {
            "db_latency_ms": round(db_latency_ms, 2) if db_latency_ms else None,
            "redis_latency_ms": round(redis_latency_ms, 2)
            if redis_latency_ms
            else None,
            "deriv_last_tick": time.strftime("%Y-%m-%d %H:%M:%S"),
            **sys_metrics,
        },
    }


# ===============================================================
# Broadcasting
# ===============================================================
async def broadcast_update(data: dict):
    """Send system status payload to all connected clients."""
    payload = json.dumps({"type": "system_status", "data": data})
    async with _lock:
        dead = []
        for ws in list(_clients):
            if not await safe_send_text(ws, payload):
                dead.append(ws)
        for ws in dead:
            _clients.discard(ws)


# ===============================================================
# WebSocket endpoint
# ===============================================================
@router.websocket("/status")
async def ws_system_status(ws: WebSocket, db=Depends(get_db), redis=Depends(redis_dep)):
    """Continuously broadcast system health + resource metrics every 5s."""
    await ws.accept()
    _clients.add(ws)

    try:
        while True:
            status = await collect_status(db, redis)

            # --- Save sample to Redis ring buffer ---
            sample = {
                "t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "cpu": status["metrics"]["cpu_usage"],
                "mem": status["metrics"]["memory_usage"],
                "disk_read": status["metrics"]["disk_read_kbps"],
                "disk_write": status["metrics"]["disk_write_kbps"],
                "net_up": status["metrics"]["net_up_kbps"],
                "net_down": status["metrics"]["net_down_kbps"],
            }
            await _append_metric_sample(redis, sample)

            await broadcast_update(status)
            await asyncio.sleep(5)

    except WebSocketDisconnect:
        _clients.discard(ws)
    except Exception as e:
        _clients.discard(ws)
        logger.warning(f"WS broadcast error: {e}")


# ===============================================================
# Background metrics collector
# ===============================================================
async def background_metrics_collector(db_factory, redis):
    """Continuously record system metrics to Redis, even without clients."""

    # If someone accidentally passed the function instead of an instance
    if callable(redis):
        redis = await redis()  # convert to proper Redis connection

    while True:
        try:
            # Create new DB session in thread pool to avoid blocking
            def _get_db_session():
                return next(db_factory())
            
            db = await asyncio.to_thread(_get_db_session)
            try:
                status = await collect_status(db, redis)
                sample = {
                    "t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "cpu": status["metrics"]["cpu_usage"],
                    "mem": status["metrics"]["memory_usage"],
                    "disk_read": status["metrics"]["disk_read_kbps"],
                    "disk_write": status["metrics"]["disk_write_kbps"],
                    "net_up": status["metrics"]["net_up_kbps"],
                    "net_down": status["metrics"]["net_down_kbps"],
                }
                await _append_metric_sample(redis, sample)
            finally:
                # Close DB session in thread pool
                await asyncio.to_thread(db.close)
            await asyncio.sleep(5)
        except Exception as e:
            logger.warning(f"Metrics collector error: {e}")
            await asyncio.sleep(10)