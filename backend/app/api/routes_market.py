"""
Market data routes
------------------
Provides:
- WebSocket tick proxy per symbol:        /market/ws/ticks?symbol=R_50
- Server-Sent Events (optional):          /market/subscribe?symbol=R_50
- 🔴 NEW: Global sentiment WebSocket:     /market/ws/sentiment
    Broadcasts AI signals (action + confidence) in real time for every tick
    seen by the Deriv WS client. Ideal for SentimentPulse and dashboards.

Message shape (/ws/sentiment):
{
  "type": "sentiment",
  "symbol": "R_50",
  "ai_action": "BUY" | "SELL" | "HOLD",
  "ai_confidence": 0.73,
  "timestamp": 1731000123
}
"""

from __future__ import annotations

import asyncio
import json
from typing import Set, Callable, Awaitable

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import StreamingResponse

from app.integrations.deriv_ws import stream_ticks, on_tick
from app.services.learning_engine import recommend
from app.utils.websocket import safe_send_text

router = APIRouter(prefix="/market", tags=["market"])

# -------------------------------------------------------------------
# Internal: global sentiment WS hub (very lightweight)
# -------------------------------------------------------------------
_SENTIMENT_CLIENTS: Set[WebSocket] = set()
_SENTIMENT_LOCK = asyncio.Lock()


async def _broadcast_sentiment(payload: dict) -> None:
    """Send a JSON payload to all connected /ws/sentiment clients."""
    msg = json.dumps(payload)
    dead: list[WebSocket] = []
    async with _SENTIMENT_LOCK:
        for ws in list(_SENTIMENT_CLIENTS):
            if not await safe_send_text(ws, msg):
                dead.append(ws)
        # remove broken sockets
        for ws in dead:
            try:
                _SENTIMENT_CLIENTS.discard(ws)
            except Exception:
                pass


# -------------------------------------------------------------------
# 1) WebSocket proxy: per-symbol price + AI overlay
# -------------------------------------------------------------------
@router.websocket("/ws/ticks")
async def ws_ticks(ws: WebSocket, symbol: str = "R_50"):
    """
    Forward live tick data for a given symbol to the frontend client.
    Also pushes the AI decision (from learning_engine.recommend).
    """
    await ws.accept()
    # ensure backend streaming is running for at least this symbol
    await stream_ticks([symbol])

    async def push_tick(sym: str, price: float, epoch: int):
        rec = recommend(sym)
        payload = {
            "symbol": sym,
            "price": price,
            "timestamp": epoch,
            "ai_action": rec.get("action", "HOLD"),
            "ai_confidence": rec.get("confidence", 0.0),
        }
        # If send fails, client disconnected - will be handled by main loop
        await safe_send_text(ws, json.dumps(payload))

    unsubscribe = await on_tick(symbol, push_tick)
    try:
        # keep the socket open; we don't expect client messages here
        while True:
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        try:
            await unsubscribe()
        except Exception:
            pass


# -------------------------------------------------------------------
# 2) SSE (optional) for simple UIs
# -------------------------------------------------------------------
@router.get("/subscribe")
async def sse_subscribe(request: Request, symbol: str = "R_50"):
    """
    Simpler alternative to WebSocket.
    Emits text/event-stream lines with AI overlay.
    """
    await stream_ticks([symbol])
    queue: asyncio.Queue[str] = asyncio.Queue()

    async def cb(sym: str, price: float, epoch: int):
        rec = recommend(sym)
        payload = {
            "symbol": sym,
            "price": price,
            "timestamp": epoch,
            "ai_action": rec.get("action", "HOLD"),
            "ai_confidence": rec.get("confidence", 0.0),
        }
        await queue.put(json.dumps(payload))

    unsubscribe = await on_tick(symbol, cb)

    async def event_generator():
        try:
            while True:
                if await request.is_disconnected():
                    break
                msg = await queue.get()
                yield f"data: {msg}\n\n"
        finally:
            await unsubscribe()

    headers = {"Content-Type": "text/event-stream"}
    return StreamingResponse(event_generator(), headers=headers)


# -------------------------------------------------------------------
# 3) 🔴 NEW: Global sentiment WebSocket
# -------------------------------------------------------------------
@router.websocket("/ws/sentiment")
async def ws_sentiment(ws: WebSocket):
    """
    Broadcast AI decisions (action + confidence) for every tick seen by
    the Deriv WS stream, across ALL subscribed symbols in the backend.

    Frontend can connect once:
      ws://<host>:9021/market/ws/sentiment
    and receive messages like:
      {"type":"sentiment","symbol":"R_50","ai_action":"BUY","ai_confidence":0.62,"timestamp":...}
    """
    await ws.accept()
    # register
    async with _SENTIMENT_LOCK:
        _SENTIMENT_CLIENTS.add(ws)

    # Ensure baseline stream is running (at least the default symbol);
    # Additional symbols will be added automatically by other parts of the app
    await stream_ticks()

    # Hook: on every symbol tick, broadcast current recommendation
    # We register one shared callback per connection; the callback itself
    # doesn't capture `ws`, it fans out via _broadcast_sentiment().
    # Hook: on every symbol tick, broadcast current recommendation
    async def fanout(sym: str, price: float, epoch: int):
        rec = recommend(sym)

        # --- Emit symbol-level sentiment ---
        await _broadcast_sentiment({
            "type": "sentiment",
            "symbol": sym,
            "ai_action": rec.get("action", "HOLD"),
            "ai_confidence": rec.get("confidence", 0.0),
            "timestamp": epoch,
        })

        # --- Compute and broadcast aggregates (rolling snapshot) ---
        from app.services.learning_engine import _engine
        all_recos = _engine.last_reco.values()
        buys = [r for r in all_recos if r["action"] == "BUY"]
        sells = [r for r in all_recos if r["action"] == "SELL"]
        holds = [r for r in all_recos if r["action"] == "HOLD"]
        total = len(all_recos) or 1

        payload = {
            "type": "aggregate",
            "timestamp": epoch,
            "buy_ratio": len(buys) / total,
            "sell_ratio": len(sells) / total,
            "hold_ratio": len(holds) / total,
            "avg_confidence": sum(r["confidence"] for r in all_recos) / total,
        }
        await _broadcast_sentiment(payload)