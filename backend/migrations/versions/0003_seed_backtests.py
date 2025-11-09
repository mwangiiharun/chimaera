"""Seed realistic backtest results for initial strategies."""

from alembic import op
from sqlalchemy.sql import text
from datetime import datetime, timedelta
import uuid
import random

# Revision identifiers
revision = "0003_seed_backtests"
down_revision = "0002_seed_initial_strategies"
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()

    # Fetch existing strategies
    strategies = conn.execute(text("SELECT id, name, symbol, timeframe FROM strategies")).fetchall()
    if not strategies:
        print("⚠️ No strategies found — please run 0002_seed_initial_strategies first.")
        return

    # Check if backtests already exist
    count = conn.execute(text("SELECT COUNT(*) FROM backtests")).scalar()
    if count and count > 0:
        print("✅ Backtests already exist — skipping seed.")
        return

    now = datetime.utcnow()
    rows = []

    for s in strategies:
        sid = s._mapping["id"]
        symbol = s._mapping["symbol"]
        timeframe = s._mapping["timeframe"]

        # Simulate PnL stats
        profit_percent = round(random.uniform(2.5, 14.0), 2)
        sharpe_ratio = round(random.uniform(1.1, 3.8), 2)
        status = "COMPLETED"

        rows.append(
            {
                "id": str(uuid.uuid4()),
                "strategy_id": sid,
                "symbol": symbol,
                "timeframe": timeframe,
                "profit_percent": profit_percent,
                "sharpe_ratio": sharpe_ratio,
                "status": status,
                "created_at": now - timedelta(days=random.randint(3, 20)),
            }
        )

    for r in rows:
        conn.execute(
            text("""
                INSERT INTO backtests
                (id, strategy_id, symbol, timeframe, profit_percent, sharpe_ratio, status, created_at)
                VALUES (:id, :strategy_id, :symbol, :timeframe, :profit_percent, :sharpe_ratio, :status, :created_at)
            """),
            r,
        )

    print(f"📈 Seeded {len(rows)} backtests for {len(strategies)} strategies.")


def downgrade():
    conn = op.get_bind()
    conn.execute(text("DELETE FROM backtests WHERE status = 'COMPLETED'"))
    print("🧹 Removed seeded backtests.")