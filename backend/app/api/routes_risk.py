from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List
from app.services.db import get_db
from app.models.risk import RiskPolicy

router = APIRouter(prefix="/risk", tags=["Risk Policies"])


@router.get("/", response_model=List[dict])
def list_policies(db: Session = Depends(get_db)):
    """
    Return all active risk policies.
    """
    policies = db.query(RiskPolicy).order_by(RiskPolicy.created_at.desc()).all()
    return [
        {
            "id": str(p.id),
            "name": p.name,
            "max_drawdown_pct": p.max_drawdown_pct,
            "daily_loss_limit_pct": p.daily_loss_limit_pct,
            "position_size_pct": p.position_size_pct,
            "cooldown_seconds": p.cooldown_seconds,
            "created_at": p.created_at.isoformat(),
        }
        for p in policies
    ]


@router.get("/{policy_id}", response_model=dict)
def get_policy(policy_id: str, db: Session = Depends(get_db)):
    """
    Get a specific risk policy by ID.
    """
    policy = db.query(RiskPolicy).filter(RiskPolicy.id == policy_id).first()
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")
    return {
        "id": str(policy.id),
        "name": policy.name,
        "max_drawdown_pct": policy.max_drawdown_pct,
        "daily_loss_limit_pct": policy.daily_loss_limit_pct,
        "position_size_pct": policy.position_size_pct,
        "cooldown_seconds": policy.cooldown_seconds,
        "created_at": policy.created_at.isoformat(),
    }


@router.post("/", response_model=dict)
def create_policy(payload: dict, db: Session = Depends(get_db)):
    """
    Create a new risk policy configuration.
    """
    if "name" not in payload:
        raise HTTPException(status_code=400, detail="Missing 'name' field")

    policy = RiskPolicy(
        name=payload["name"],
        max_drawdown_pct=payload.get("max_drawdown_pct", 10.0),
        daily_loss_limit_pct=payload.get("daily_loss_limit_pct", 5.0),
        position_size_pct=payload.get("position_size_pct", 2.0),
        cooldown_seconds=payload.get("cooldown_seconds", 60),
        created_at=datetime.utcnow(),
    )
    db.add(policy)
    db.commit()
    db.refresh(policy)
    return {
        "id": str(policy.id),
        "name": policy.name,
        "max_drawdown_pct": policy.max_drawdown_pct,
        "daily_loss_limit_pct": policy.daily_loss_limit_pct,
        "position_size_pct": policy.position_size_pct,
        "cooldown_seconds": policy.cooldown_seconds,
    }


@router.delete("/{policy_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_policy(policy_id: str, db: Session = Depends(get_db)):
    """
    Remove a risk policy.
    """
    policy = db.query(RiskPolicy).filter(RiskPolicy.id == policy_id).first()
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")
    db.delete(policy)
    db.commit()
    return None