from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.services.db import get_db
from app.models.strategy import Strategy
from typing import List
from datetime import datetime

router = APIRouter(prefix="/strategies", tags=["Strategies"])


@router.get("/", response_model=List[dict])
def list_strategies(db: Session = Depends(get_db)):
    """
    Return all registered strategies.
    """
    strategies = db.query(Strategy).order_by(Strategy.created_at.desc()).all()
    return [
        {
            "id": str(s.id),
            "name": s.name,
            "description": s.description,
            "created_at": s.created_at.isoformat(),
        }
        for s in strategies
    ]


@router.get("/{strategy_id}", response_model=dict)
def get_strategy(strategy_id: str, db: Session = Depends(get_db)):
    """
    Fetch a single strategy by ID.
    """
    strategy = db.query(Strategy).filter(Strategy.id == strategy_id).first()
    if not strategy:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Strategy not found")
    return {
        "id": str(strategy.id),
        "name": strategy.name,
        "description": strategy.description,
        "graph": strategy.graph,
        "created_at": strategy.created_at.isoformat(),
    }


@router.post("/", response_model=dict)
def create_strategy(payload: dict, db: Session = Depends(get_db)):
    """
    Create a new trading strategy with optional graph data.
    """
    if "name" not in payload:
        raise HTTPException(status_code=400, detail="Missing 'name' field")

    new_strategy = Strategy(
        name=payload["name"],
        description=payload.get("description"),
        graph=payload.get("graph", {}),
        created_at=datetime.utcnow(),
    )

    db.add(new_strategy)
    db.commit()
    db.refresh(new_strategy)

    return {
        "id": str(new_strategy.id),
        "name": new_strategy.name,
        "description": new_strategy.description,
        "graph": new_strategy.graph,
        "created_at": new_strategy.created_at.isoformat(),
    }


@router.delete("/{strategy_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_strategy(strategy_id: str, db: Session = Depends(get_db)):
    """
    Delete a strategy and cascade-delete its backtests and runs.
    """
    strategy = db.query(Strategy).filter(Strategy.id == strategy_id).first()
    if not strategy:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Strategy not found")

    db.delete(strategy)
    db.commit()
    return None