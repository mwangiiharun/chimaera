"""
routes_autotrader.py
--------------------------------------------
Handles global Auto-Trading state + realtime broadcast.
Integrated with Deriv-based trading loop.
"""

import json
import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from loguru import logger
from app.services.db import get_redis
from app.services import auto_trader
from app.core.config import settings
from app.utils.websocket import safe_send_text

router = APIRouter(prefix="/autotrader", tags=["autotrader"])

REDIS_KEY = "chimaera:autotrader:state"
_clients: set[WebSocket] = set()
_lock = asyncio.Lock()


# --- Helpers -------------------------------------------------
async def _load_state(redis) -> dict:
    try:
        data = await redis.get(REDIS_KEY)
        if not data:
            return {"enabled": False}
        return json.loads(data)
    except Exception as e:
        logger.warning(f"[AutoTrader] Redis load failed: {e}")
        return {"enabled": False}


async def _save_state(redis, state: dict):
    try:
        await redis.set(REDIS_KEY, json.dumps(state))
    except Exception as e:
        logger.warning(f"[AutoTrader] Redis save failed: {e}")


async def _broadcast(state: dict):
    """Notify all connected clients of the new state."""
    payload = json.dumps({"type": "autotrader_state", "data": state})
    async with _lock:
        dead = []
        for ws in list(_clients):
            if not await safe_send_text(ws, payload):
                dead.append(ws)
        for ws in dead:
            _clients.discard(ws)


# --- REST routes ---------------------------------------------
@router.get("/status")
async def get_status(redis=Depends(get_redis)):
    """Return current trading state."""
    return await _load_state(redis)


@router.post("/toggle")
async def toggle_state(payload: dict, redis=Depends(get_redis)):
    """Enable/disable auto-trader and broadcast."""
    current = await _load_state(redis)
    enabled = payload.get("enabled", not current["enabled"])
    new_state = {"enabled": bool(enabled)}
    await _save_state(redis, new_state)

    if enabled:
        asyncio.create_task(auto_trader.run(settings.DERIV_SYMBOL))
    else:
        await auto_trader.stop()

    await _broadcast(new_state)
    return new_state


# --- WebSocket endpoint --------------------------------------
@router.websocket("/ws/status")
async def ws_status(ws: WebSocket, redis=Depends(get_redis)):
    """Real-time broadcast of trading status."""
    await ws.accept()
    _clients.add(ws)

    try:
        # Send initial state immediately
        state = await _load_state(redis)
        await safe_send_text(ws, json.dumps({"type": "autotrader_state", "data": state}))

        # Keep alive (noop loop)
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        _clients.discard(ws)
    except Exception as e:
        _clients.discard(ws)
        logger.warning(f"AutoTraderWS error: {e}")
        raise