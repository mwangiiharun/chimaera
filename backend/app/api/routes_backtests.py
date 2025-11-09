"""
routes_backtests.py
-------------------
Endpoints for managing backtests on strategies.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.services.db import get_db
from app.models.backtest import Backtest
from app.models.strategy import Strategy
from loguru import logger
import uuid
import random
from datetime import datetime

router = APIRouter(prefix="/backtests", tags=["Backtests"])


@router.get("")
def list_backtests(db: Session = Depends(get_db)):
    """List all backtests."""
    stmt = select(Backtest).order_by(Backtest.created_at.desc()).limit(100)
    return db.scalars(stmt).all()


@router.get("/{backtest_id}")
def get_backtest(backtest_id: uuid.UUID, db: Session = Depends(get_db)):
    """Fetch a specific backtest by ID."""
    backtest = db.get(Backtest, backtest_id)
    if not backtest:
        raise HTTPException(status_code=404, detail="Backtest not found")
    return backtest


@router.post("/new/{strategy_id}")
def create_backtest(strategy_id: uuid.UUID, db: Session = Depends(get_db)):
    """Simulate a backtest for a given strategy (demo)."""
    strategy = db.get(Strategy, strategy_id)
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")

    fake_result = {
        "profit_percent": round(random.uniform(-10, 25), 2),
        "sharpe_ratio": round(random.uniform(-1.0, 3.0), 2),
        "win_rate": round(random.uniform(40, 90), 2),
    }

    backtest = Backtest(
        id=uuid.uuid4(),
        strategy_id=strategy_id,
        symbol="R_50",
        timeframe="1m",
        profit_percent=fake_result["profit_percent"],
        sharpe_ratio=fake_result["sharpe_ratio"],
        status="COMPLETED",
        created_at=datetime.utcnow(),
    )

    db.add(backtest)
    db.commit()
    db.refresh(backtest)

    return backtest