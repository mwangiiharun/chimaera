"""
/market/ws/signals (Redis-enabled)
----------------------------------
Broadcasts global AI signals to all connected clients.

Each backend instance:
  • Publishes local signal updates into Redis channel 'signals'
  • Subscribes to that channel and rebroadcasts to WS clients
This keeps sentiment views consistent across replicas.
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import asyncio
import json
import redis.asyncio as aioredis
from app.services.learning_engine import recommend
from app.integrations.deriv_ws import subscribe, unsubscribe
from app.core.config import settings
from app.utils.websocket import safe_send_text

router = APIRouter(prefix="/market", tags=["market"])

# In-memory WS clients & local signal cache
_clients: set[WebSocket] = set()
_signals: dict[str, dict] = {}
_lock = asyncio.Lock()

REDIS_CHANNEL = "signals"
_redis_pub: aioredis.Redis | None = None
_redis_sub_task: asyncio.Task | None = None


async def _get_redis() -> aioredis.Redis:
    global _redis_pub
    if not _redis_pub:
        _redis_pub = await aioredis.from_url(
            f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}",
            decode_responses=True,
        )
    return _redis_pub


async def _broadcast(msg: dict):
    """Send to all connected WebSocket clients."""
    dead = []
    msg_str = json.dumps(msg)
    for ws in list(_clients):
        if not await safe_send_text(ws, msg_str):
            dead.append(ws)
    for d in dead:
        _clients.discard(d)


async def _publish_signal(data: dict):
    """Publish to Redis channel."""
    try:
        r = await _get_redis()
        await r.publish(REDIS_CHANNEL, json.dumps(data))

        #Persist global snapshot
        snapshot = {**_signals}

        await r.set("signals_snapshot", json.dumps(snapshot))
    except Exception as e:
        # Suppress routine publish errors
        pass


async def _on_tick(symbol: str, price: float, epoch: int):
    rec = recommend(symbol)
    msg = {
        "symbol": symbol,
        "price": price,
        "action": rec["action"],
        "confidence": rec["confidence"],
    }

    _signals[symbol] = msg
    await _broadcast(msg)
    await _publish_signal(msg)


async def _subscribe_redis():
    """Background listener that rebroadcasts messages from other replicas."""
    try:
        r = await _get_redis()
        pubsub = r.pubsub()
        await pubsub.subscribe(REDIS_CHANNEL)
        async for message in pubsub.listen():
            if message["type"] != "message":
                continue
            data = json.loads(message["data"])
            _signals[data["symbol"]] = data
            await _broadcast(data)
    except Exception as e:
        # Auto-reconnect on error
        await asyncio.sleep(2)
        asyncio.create_task(_subscribe_redis())


@router.websocket("/ws/signals")
async def ws_signals(ws: WebSocket):
    """Broadcast every signal update as live JSON to connected dashboards."""
    await ws.accept()
    async with _lock:
        _clients.add(ws)

    # start subscriber if not already
    global _redis_sub_task
    if not _redis_sub_task or _redis_sub_task.done():
        _redis_sub_task = asyncio.create_task(_subscribe_redis())

    # send current snapshot
    for sym, data in _signals.items():
        await safe_send_text(ws, json.dumps(data))

    # subscribe to Deriv stream (demo token)
    default_symbol = settings.DERIV_SYMBOL or "R_50"
    subscribe(default_symbol, _on_tick)

    try:
        while True:
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        async with _lock:
            _clients.discard(ws)
    finally:
        unsubscribe(default_symbol, _on_tick)