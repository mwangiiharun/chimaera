"""Seed global risk policies."""

from alembic import op
from sqlalchemy.sql import text
from datetime import datetime
import uuid

# Revision identifiers
revision = "0006_seed_risk_policies"
down_revision = "0005_seed_runs"
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()

    count = conn.execute(text("SELECT COUNT(*) FROM risk_policies")).scalar()
    if count and count > 0:
        print("✅ Risk policies already exist — skipping seed.")
        return

    now = datetime.utcnow()
    policies = [
        {
            "id": str(uuid.uuid4()),
            "name": "Conservative",
            "max_drawdown_pct": 3.0,
            "daily_loss_limit_pct": 1.5,
            "position_size_pct": 2.0,
            "cooldown_seconds": 180,
            "description": "Low-risk profile prioritizing capital preservation with strict drawdown limits.",
            "created_at": now,
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Moderate",
            "max_drawdown_pct": 5.0,
            "daily_loss_limit_pct": 2.5,
            "position_size_pct": 5.0,
            "cooldown_seconds": 90,
            "description": "Balanced profile blending steady growth with moderate risk tolerance.",
            "created_at": now,
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Aggressive",
            "max_drawdown_pct": 10.0,
            "daily_loss_limit_pct": 5.0,
            "position_size_pct": 10.0,
            "cooldown_seconds": 45,
            "description": "High-risk, high-reward profile optimized for rapid strategy iteration.",
            "created_at": now,
        },
    ]

    for p in policies:
        conn.execute(
            text("""
                INSERT INTO risk_policies
                (id, name, max_drawdown_pct, daily_loss_limit_pct, position_size_pct, cooldown_seconds, description, created_at)
                VALUES (:id, :name, :max_drawdown_pct, :daily_loss_limit_pct, :position_size_pct, :cooldown_seconds, :description, :created_at)
            """),
            p,
        )

    print(f"🧩 Seeded {len(policies)} risk policies: Conservative, Moderate, Aggressive.")


def downgrade():
    conn = op.get_bind()
    conn.execute(text("DELETE FROM risk_policies"))
    print("🧹 Removed seeded risk policies.")