from sqlalchemy.orm import Session
from loguru import logger
from app.services.db import SessionLocal
from app.models.strategy import Strategy

DEFAULT_STRATEGIES = [
    {
        "name": "SMA Crossover (R_50, 1m)",
        "description": "Classic short/long SMA crossover on synthetic R_50.",
        "graph": {
            "nodes": [
                {"id": "feed", "type": "market_feed", "params": {"symbol": "R_50", "timeframe": "1m"}},
                {"id": "sma", "type": "sma_crossover", "params": {"short": 5, "long": 20}},
                {"id": "risk", "type": "risk_gate", "params": {"position_pct": 1.0}},
                {"id": "exec", "type": "order_exec", "params": {"stake": 1.0}},
            ],
            "edges": [
                ["feed", "sma"],
                ["sma", "risk"],
                ["risk", "exec"],
            ],
        },
    },
    {
        "name": "Breakout (R_75, 1m)",
        "description": "Simple breakout above rolling max triggers BUY; below rolling min triggers SELL.",
        "graph": {
            "nodes": [
                {"id": "feed", "type": "market_feed", "params": {"symbol": "R_75", "timeframe": "1m"}},
                {"id": "breakout", "type": "breakout", "params": {"lookback": 30}},
                {"id": "risk", "type": "risk_gate", "params": {"position_pct": 0.8}},
                {"id": "exec", "type": "order_exec", "params": {"stake": 1.5}},
            ],
            "edges": [
                ["feed", "breakout"],
                ["breakout", "risk"],
                ["risk", "exec"],
            ],
        },
    },
]

def import_strategies() -> None:
    """
    Idempotently seed a few realistic strategies for first run.
    """
    db: Session = SessionLocal()
    try:
        for s in DEFAULT_STRATEGIES:
            exists = db.query(Strategy).filter(Strategy.name == s["name"]).first()
            if not exists:
                obj = Strategy(name=s["name"], description=s["description"], graph=s["graph"])
                db.add(obj)
                logger.info(f"[Seed] Added strategy: {s['name']}")
        db.commit()
    except Exception as e:
        logger.warning(f"[Seed] Failed to import strategies: {e}")
        db.rollback()
    finally:
        db.close()