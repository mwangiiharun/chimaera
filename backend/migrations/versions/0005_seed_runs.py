"""Seed simulated live runs and risk stats for initial strategies."""

from alembic import op
from sqlalchemy.sql import text
from datetime import datetime, timedelta
import uuid
import random
import json

# Revision identifiers
revision = "0005_seed_runs"
down_revision = "0004_seed_trades"  # keep order exactly as you mentioned
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()

    # Fetch strategies for linking runs
    strategies = conn.execute(text("SELECT id, symbol, name FROM strategies")).fetchall()
    if not strategies:
        print("⚠️ No strategies found — please run 0002_seed_initial_strategies first.")
        return

    # Skip if runs already exist
    count = conn.execute(text("SELECT COUNT(*) FROM runs")).scalar()
    if count and count > 0:
        print("✅ Runs already exist — skipping seed.")
        return

    now = datetime.utcnow()
    seeded = 0

    for s in strategies:
        sid = s._mapping["id"]
        symbol = s._mapping["symbol"]
        name = s._mapping["name"]

        run_id = str(uuid.uuid4())
        profit_today = round(random.uniform(-0.8, 3.2), 2)
        max_drawdown = round(random.uniform(2.0, 8.0), 2)
        win_rate = round(random.uniform(45.0, 68.0), 2)
        exposure = round(random.uniform(12.0, 40.0), 2)
        avg_conf = round(random.uniform(0.35, 0.85), 2)
        active_positions = random.randint(1, 4)
        cooldown_seconds = random.randint(30, 180)

        # JSON risk summary block
        risk_summary = {
            "max_drawdown_pct": max_drawdown,
            "daily_loss_limit_pct": 5.0,
            "position_size_pct": round(exposure / 10, 2),
            "cooldown_seconds": cooldown_seconds,
            "avg_confidence": avg_conf,
        }

        row = {
            "id": run_id,
            "strategy_id": sid,
            "symbol": symbol,
            "status": "RUNNING",
            "profit_today_pct": profit_today,
            "win_rate": win_rate,
            "active_positions": active_positions,
            "risk_summary": json.dumps(risk_summary),
            "started_at": now - timedelta(hours=random.randint(3, 24)),
            "updated_at": now,
        }

        conn.execute(
            text("""
                INSERT INTO runs
                (id, strategy_id, symbol, status, profit_today_pct, win_rate,
                 active_positions, risk_summary, started_at, updated_at)
                VALUES (:id, :strategy_id, :symbol, :status, :profit_today_pct,
                        :win_rate, :active_positions, CAST(:risk_summary AS JSONB),
                        :started_at, :updated_at)
            """),
            row,
        )
        seeded += 1

    print(f"🚀 Seeded {seeded} live runs for {len(strategies)} strategies.")


def downgrade():
    conn = op.get_bind()
    conn.execute(text("DELETE FROM runs WHERE status = 'RUNNING'"))
    print("🧹 Removed seeded runs.")