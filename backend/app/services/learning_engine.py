"""
Advanced online learning engine (RLS-based) for Chimaera.

- Per-symbol adaptive model using Recursive Least Squares (RLS)
- Rich short-horizon feature vector (momentum, volatility, trend, time-of-day)
- Produces BUY/SELL/HOLD with confidence on every tick
- Compatible with existing imports: from app.services.learning_engine import on_price, recommend

Notes:
- Requires NumPy (already in requirements)
"""

from __future__ import annotations
from dataclasses import dataclass, field
from collections import deque
from typing import Deque, Dict, Optional, Tuple
import time
import math
import numpy as np

from app.services.sentiment_hub import publish_signal


# === Config ===
MAX_WINDOW = 256           # rolling price window size
FEATURE_LEN = 7            # must match _build_features()
INIT_COVAR = 1000.0        # high initial uncertainty
BUY_TH = 2e-4              # ~0.02% predicted return threshold -> BUY
SELL_TH = -2e-4            # ~-0.02% predicted return threshold -> SELL
CONF_SCALE = 1000.0        # scale predicted return into [0,1] confidence


@dataclass
class SymbolModel:
    window: Deque[float] = field(default_factory=lambda: deque(maxlen=MAX_WINDOW))
    weights: np.ndarray = field(default_factory=lambda: np.zeros(FEATURE_LEN))
    P: np.ndarray = field(default_factory=lambda: np.eye(FEATURE_LEN) * INIT_COVAR)
    last_price: float = 0.0
    last_ts: float = 0.0
    ticks: int = 0


class AdaptiveRLSEngine:
    """
    Online RLS predictor per symbol.

    Methods:
      - update_tick(symbol, price, ts): push new price; returns recommendation dict
      - recommend(symbol): return last computed recommendation (or HOLD if cold)
    """

    def __init__(self):
        self.models: Dict[str, SymbolModel] = {}
        self.last_reco: Dict[str, Dict] = {}

    def _get(self, symbol: str) -> SymbolModel:
        m = self.models.get(symbol)
        if m is None:
            m = SymbolModel()
            self.models[symbol] = m
        return m

    @staticmethod
    def _build_features(win: Deque[float]) -> Optional[np.ndarray]:
        """Construct rich feature vector for last window segment."""
        if len(win) < 20:
            return None

        arr = np.asarray(win, dtype=float)
        rets = np.diff(arr) / arr[:-1]
        if rets.size < 10:
            return None

        now = time.time()

        mom_s = float(np.mean(rets[-3:]))               # short momentum
        vol_s = float(np.std(rets[-5:]) + 1e-9)         # short volatility
        r_last = float(rets[-1])                        # last return
        r10 = float(np.mean(rets[-10:]))
        r20 = float(np.mean(rets[-20:]))
        trend = r10 - r20                               # trend strength
        day_pos = (now % 86400.0) / 86400.0
        t_sin = math.sin(2 * math.pi * day_pos)
        t_cos = math.cos(2 * math.pi * day_pos)

        return np.array([mom_s, vol_s, r_last, trend, t_sin, t_cos, 1.0], dtype=float)

    def _rls_update(self, model: SymbolModel, x: np.ndarray, y: float) -> None:
        """Standard RLS update."""
        P, w = model.P, model.weights
        Px = P @ x
        denom = 1.0 + float(x.T @ Px)
        K = Px / denom
        err = y - float(w.T @ x)
        w_new = w + K * err
        P_new = (np.eye(P.shape[0]) - np.outer(K, x)) @ P
        model.weights, model.P = w_new, P_new

    def _decide(self, pred_ret: float) -> Tuple[str, float]:
        if pred_ret > BUY_TH:
            action = "BUY"
        elif pred_ret < SELL_TH:
            action = "SELL"
        else:
            action = "HOLD"
        conf = min(abs(pred_ret) * CONF_SCALE, 1.0)
        return action, float(conf)

    def update_tick(self, symbol: str, price: float, ts: Optional[float] = None) -> Dict:
        """Push a new price, update model, and compute a recommendation."""
        model = self._get(symbol)
        model.window.append(price)
        model.last_price = price
        model.last_ts = ts or time.time()
        model.ticks += 1

        x = self._build_features(model.window)
        if x is None:
            reco = {
                "symbol": symbol,
                "action": "HOLD",
                "confidence": 0.0,
                "details": {
                    "reason": "cold_start",
                    "ticks": model.ticks,
                    "last_price": price,
                },
            }
            self.last_reco[symbol] = reco
            return reco

        arr = np.asarray(model.window, dtype=float)
        y = float((arr[-1] - arr[-2]) / arr[-2])
        self._rls_update(model, x, y)
        pred = float(model.weights.T @ x)
        action, conf = self._decide(pred)

        reco = {
            "symbol": symbol,
            "action": action,
            "confidence": conf,
            "details": {
                "predicted_return": pred,
                "weights": model.weights.tolist(),
                "last_price": price,
                "ticks": model.ticks,
            },
        }
        self.last_reco[symbol] = reco
        return reco

    def recommend(self, symbol: str) -> Dict:
        """Return last computed recommendation or a neutral HOLD."""
        last = self.last_reco.get(symbol)
        if last:
            return last
        return {
            "symbol": symbol,
            "action": "HOLD",
            "confidence": 0.0,
            "details": {"reason": "no_data"},
        }

# === Singleton & adapter kept for backward compatibility ===
_engine = AdaptiveRLSEngine()

import asyncio
from app.services.sentiment_hub import publish_signal  # 👈 add this import

async def _maybe_publish(symbol: str, reco: Dict):
    try:
        await publish_signal(symbol, reco["action"], reco["confidence"])
    except Exception as e:
        # Suppress routine publish failures
        pass

# Track publish tasks to prevent memory leaks
_publish_tasks: set[asyncio.Task] = set()

def _cleanup_done_tasks():
    """Remove completed tasks from tracking set."""
    global _publish_tasks
    done = {t for t in _publish_tasks if t.done()}
    _publish_tasks -= done
    # Consume exceptions from done tasks
    for t in done:
        try:
            t.exception()
        except Exception:
            pass

def on_price(symbol: str, price: float, ts: Optional[float] = None) -> Dict:
    """Adapter used by Deriv WS and Market routes."""
    reco = _engine.update_tick(symbol, price, ts)
    # fire-and-forget publish so this remains sync-safe
    try:
        task = asyncio.create_task(_maybe_publish(symbol, reco))
        _publish_tasks.add(task)
        # Clean up old tasks periodically
        if len(_publish_tasks) > 50:
            _cleanup_done_tasks()
    except RuntimeError:
        # if outside event loop, ignore
        pass
    return reco


def recommend(symbol: str) -> Dict:
    """Optional public accessor for current recommendation state."""
    return _engine.recommend(symbol)