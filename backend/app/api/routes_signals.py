"""
routes_signals.py
───────────────────────────────────────────────
Provides real-time global AI signal streaming over WebSocket.

Endpoint:
    ws://<api-host>:9021/market/ws/signals

Messages look like:
    {
      "symbol": "R_50",
      "action": "BUY",
      "confidence": 0.78
    }

Frontend components (like TradeAssistant) can subscribe to this feed
to see live global AI sentiment updates from all running traders.
"""
import contextlib

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import asyncio
import json
from app.services.sentiment_hub import subscribe_signals
from app.utils.websocket import safe_send_text

router = APIRouter(prefix="/market/ws", tags=["signals"])


@router.websocket("/signals")
async def ws_signals(ws: WebSocket):
    """WebSocket bridge → Redis pub/sub channel."""
    await ws.accept()

    try:
        async for msg in subscribe_signals():
            # Redis stream yields a dict with symbol/action/confidence
            if not await safe_send_text(ws, json.dumps(msg)):
                # Client disconnected, break the loop
                break
            await asyncio.sleep(0.2)
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        with contextlib.suppress(Exception):
            await ws.close()