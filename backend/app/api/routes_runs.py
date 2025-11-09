"""
routes_runs.py
---------------
Endpoints to start and monitor strategy runs.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.services.db import get_db
from app.models.strategy_run import Run
from app.models.strategy import Strategy
from loguru import logger
import uuid
from datetime import datetime

router = APIRouter(prefix="/runs", tags=["Runs"])


@router.get("")
def list_runs(db: Session = Depends(get_db)):
    """Return all active or completed runs."""
    stmt = select(Run).order_by(Run.started_at.desc()).limit(100)
    return db.scalars(stmt).all()


@router.get("/{run_id}")
def get_run(run_id: uuid.UUID, db: Session = Depends(get_db)):
    """Return details of a specific run."""
    run = db.get(Run, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@router.post("/start/{strategy_id}")
def start_run(strategy_id: uuid.UUID, db: Session = Depends(get_db)):
    """Start a new simulated run."""
    strategy = db.get(Strategy, strategy_id)
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")

    run = Run(id=uuid.uuid4(), strategy_id=strategy_id, status="RUNNING", started_at=datetime.utcnow())
    db.add(run)
    db.commit()
    db.refresh(run)

    return run


@router.post("/complete/{run_id}")
def complete_run(run_id: uuid.UUID, db: Session = Depends(get_db)):
    """Mark a run as completed."""
    run = db.get(Run, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    run.status = "COMPLETED"
    run.completed_at = datetime.utcnow()
    run.result = {"summary": "Run completed successfully."}
    db.commit()
    db.refresh(run)

    return run