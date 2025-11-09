import uuid
from datetime import datetime
from sqlalchemy import String, Float, DateTime, JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base


class Run(Base):
    __tablename__ = "runs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    strategy_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("strategies.id", ondelete="CASCADE"))
    status: Mapped[str] = mapped_column(String(50), default="RUNNING")
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)
    pnl: Mapped[float | None] = mapped_column(Float)
    result: Mapped[dict | None] = mapped_column(JSON)

    strategy: Mapped["Strategy"] = relationship("Strategy", back_populates="runs")
    trades: Mapped[list["Trade"]] = relationship("Trade", back_populates="run", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Run(status={self.status}, pnl={self.pnl})>"