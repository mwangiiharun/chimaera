"""
routes_trades.py
----------------
Exposes trade history and logging endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.services.db import get_db
from app.models.trade import Trade
from app.models.strategy_run import Run
from loguru import logger
import uuid
from datetime import datetime
import random

router = APIRouter(prefix="/trades", tags=["Trades"])


@router.get("")
def list_trades(db: Session = Depends(get_db)):
    """List all recorded trades (latest first)."""
    stmt = select(Trade).order_by(Trade.opened_at.desc()).limit(200)
    return db.scalars(stmt).all()


@router.get("/{trade_id}")
def get_trade(trade_id: uuid.UUID, db: Session = Depends(get_db)):
    """Retrieve a specific trade by ID."""
    trade = db.get(Trade, trade_id)
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found")
    return trade


@router.post("/new/{run_id}")
def create_trade(run_id: uuid.UUID, db: Session = Depends(get_db)):
    """Simulate a trade linked to a given run (demo)."""
    run = db.get(Run, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    entry_price = round(random.uniform(100.0, 120.0), 2)
    exit_price = entry_price + round(random.uniform(-3.0, 5.0), 2)
    profit_percent = ((exit_price - entry_price) / entry_price) * 100
    
    trade = Trade(
        id=uuid.uuid4(),
        run_id=run_id,
        symbol="R_50",
        side=random.choice(["BUY", "SELL"]),
        entry_price=entry_price,
        exit_price=exit_price,
        profit_percent=profit_percent,
        confidence=round(random.uniform(0.6, 0.98), 2),
        is_demo=True,
        opened_at=datetime.utcnow(),
    )

    db.add(trade)
    db.commit()
    db.refresh(trade)

    return trade