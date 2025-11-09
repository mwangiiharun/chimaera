import uuid
from datetime import datetime
from sqlalchemy import String, Float, Integer, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from .base import Base


class RiskPolicy(Base):
    __tablename__ = "risk_policies"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100))
    max_drawdown_pct: Mapped[float] = mapped_column(Float, default=10.0)
    daily_loss_limit_pct: Mapped[float] = mapped_column(Float, default=5.0)
    position_size_pct: Mapped[float] = mapped_column(Float, default=2.0)
    cooldown_seconds: Mapped[int] = mapped_column(Integer, default=60)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<RiskPolicy(name={self.name})>"