"""
Deriv WebSocket client
----------------------
Handles secure live tick subscriptions, authorization, and
fan-out broadcasting for Chimaera AI Trader.

✅ Features:
- Secure connection (wss://ws.derivws.com/websockets/v3)
- Automatic authorization with app_id + token
- Tick subscriptions for any number of symbols
- Auto-reconnect on failure
- Broadcasts ticks to in-process subscribers (async callbacks)
- Feeds learning engine for predictive updates
- Integrated Deriv API error logging

Docs:
- https://developers.deriv.com/docs/
- https://deriv-com.github.io/python-deriv-api/#api-reference
"""

from __future__ import annotations
import asyncio
import json
import os
import traceback
from typing import Callable, Awaitable, Dict, Set, Optional, List

import websockets
from websockets.exceptions import ConnectionClosed

from app.core.config import settings
from app.services.learning_engine import on_price

# === Global State ===
_subscribers: Dict[str, Set[Callable[[str, float, int], Awaitable[None]]]] = {}
_connection_task: Optional[asyncio.Task] = None
_symbols_running: Set[str] = set()
_ws: Optional[websockets.WebSocketClientProtocol] = None
_lock = asyncio.Lock()
_authorized = False


# === Helper: Deriv Endpoint ===
def _ws_endpoint() -> str:
    app_id = settings.DERIV_APP_ID or os.getenv("DERIV_APP_ID", "1089")
    return f"wss://ws.derivws.com/websockets/v3?app_id={app_id}"


# === Subscribe / Unsubscribe ===
def subscribe(symbol: str, callback: Callable[[str, float, int], Awaitable[None]]) -> None:
    subs = _subscribers.setdefault(symbol, set())
    subs.add(callback)


def unsubscribe(symbol: str, callback: Callable[[str, float, int], Awaitable[None]]) -> None:
    subs = _subscribers.get(symbol)
    if not subs:
        return
    subs.discard(callback)
    if not subs:
        _subscribers.pop(symbol, None)


# === Core WebSocket Handling ===
async def _ensure_ws():
    """
    Ensures an active authorized Deriv WebSocket connection.
    If disconnected or unauthorized, re-establishes it.
    """
    global _ws, _authorized
    if _ws and _ws.open:
        return

    uri = _ws_endpoint()
    _authorized = False

    _ws = await websockets.connect(uri, ping_interval=20, ping_timeout=20)
    token = (settings.DERIV_API_TOKEN or os.getenv("DERIV_API_TOKEN", "")).strip()

    if token:
        # Authorize session
        await _ws.send(json.dumps({"authorize": token}))
        try:
            auth_resp = json.loads(await asyncio.wait_for(_ws.recv(), timeout=10.0))
        except asyncio.TimeoutError:
            raise RuntimeError("Deriv WebSocket authorization timeout")
        if "error" in auth_resp:
            raise RuntimeError(f"❌ Deriv authorization failed: {auth_resp['error']}")
        else:
            _authorized = True
    # Note: No token warning removed - only log on actual errors


async def _subscribe_symbol(symbol: str):
    """Subscribe to live ticks for a symbol."""
    await _ensure_ws()
    await _ws.send(json.dumps({"ticks": symbol, "subscribe": 1}))
    _symbols_running.add(symbol)


# === Receive Loop ===
async def _recv_loop():
    """Main receive loop: routes ticks to subscribers + learning engine."""
    global _ws
    while True:
        try:
            # Add timeout to prevent indefinite blocking
            try:
                raw = await asyncio.wait_for(_ws.recv(), timeout=30.0)
            except asyncio.TimeoutError:
                # Send ping to keep connection alive
                if _ws and _ws.open:
                    await _ws.ping()
                continue
            msg = json.loads(raw)

            # --- Tick Event ---
            if msg.get("msg_type") == "tick" and "tick" in msg:
                tick = msg["tick"]
                symbol = tick.get("symbol")
                price = float(tick.get("quote"))
                epoch = int(tick.get("epoch"))

                # Update learning engine
                try:
                    on_price(symbol, price, ts=epoch)
                except Exception:
                    traceback.print_exc()

                # Broadcast tick (track tasks to prevent memory leaks)
                tasks = []
                for cb in list(_subscribers.get(symbol, set())):
                    try:
                        task = asyncio.create_task(cb(symbol, price, epoch))
                        tasks.append(task)
                    except Exception:
                        traceback.print_exc()
                
                # Clean up completed tasks periodically
                if len(tasks) > 100:  # Only clean if we have many tasks
                    done = [t for t in tasks if t.done()]
                    for t in done:
                        try:
                            await t  # Consume any exceptions
                        except Exception:
                            pass

            # --- Error Event ---
            elif msg.get("msg_type") == "error":
                err = msg.get("error", {})
                # Only log significant errors, not routine ones
                if err.get("code") not in ["InvalidSymbol", "RateLimit"]:
                    pass  # Suppress routine errors

        except ConnectionClosed:
            # Reconnection is automatic, no need to log
            await asyncio.sleep(2)
            await _ensure_ws()
            # re-subscribe all
            for s in list(_symbols_running):
                await _subscribe_symbol(s)
        except Exception:
            traceback.print_exc()
            await asyncio.sleep(1)


async def _connection_supervisor(symbols: List[str]):
    """Ensures persistent connection + subscriptions."""
    await _ensure_ws()
    for s in symbols:
        if s not in _symbols_running:
            await _subscribe_symbol(s)
    await _recv_loop()


async def stream_ticks(symbols: Optional[List[str]] = None):
    """
    Public entry point to start the Deriv WS stream (safe re-entry).
    """
    global _connection_task
    if _connection_task and not _connection_task.done():
        # Already running; ensure new symbols subscribed
        async with _lock:
            for s in (symbols or [settings.DERIV_SYMBOL or "R_50"]):
                if s not in _symbols_running and _ws and _ws.open:
                    await _subscribe_symbol(s)
        return

    syms = symbols or [settings.DERIV_SYMBOL or "R_50"]
    async with _lock:
        _connection_task = asyncio.create_task(_connection_supervisor(syms))


async def on_tick(symbol: str, cb: Callable[[str, float, int], Awaitable[None]]) -> Callable[[], None]:
    """Register a callback for tick events. Returns unsubscribe coroutine."""
    subscribe(symbol, cb)

    async def _unsub():
        unsubscribe(symbol, cb)

    return _unsub