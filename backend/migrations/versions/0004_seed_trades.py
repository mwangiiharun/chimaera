"""Seed simulated trades for demo backtests."""

from alembic import op
from sqlalchemy.sql import text
from datetime import datetime, timedelta
import uuid
import random

# Revision identifiers
revision = "0004_seed_trades"
down_revision = "0003_seed_backtests"
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()

    # Fetch existing backtests
    backtests = conn.execute(text("SELECT id, symbol, profit_percent FROM backtests")).fetchall()
    if not backtests:
        print("⚠️ No backtests found — please run 0004_seed_backtests first.")
        return

    # Skip if trades already exist
    count = conn.execute(text("SELECT COUNT(*) FROM trades")).scalar()
    if count and count > 0:
        print("✅ Trades already exist — skipping seed.")
        return

    now = datetime.utcnow()
    total_trades = 0

    for bt in backtests:
        bt_id = bt._mapping["id"]
        symbol = bt._mapping["symbol"]
        num_trades = random.randint(20, 30)
        cumulative_profit = 0.0

        for _ in range(num_trades):
            side = random.choice(["BUY", "SELL"])
            entry_price = round(random.uniform(99.0, 101.0), 2)
            exit_price = round(entry_price * random.uniform(0.995, 1.015), 2)
            duration_min = random.randint(2, 45)

            profit_pct = ((exit_price - entry_price) / entry_price) * (
                1 if side == "BUY" else -1
            ) * 100
            cumulative_profit += profit_pct

            opened_at = now - timedelta(
                days=random.randint(5, 15), minutes=random.randint(0, 1440)
            )
            closed_at = opened_at + timedelta(minutes=duration_min)

            trade = {
                "id": str(uuid.uuid4()),
                "backtest_id": bt_id,
                "symbol": symbol,
                "side": side,
                "entry_price": entry_price,
                "exit_price": exit_price,
                "profit_percent": round(profit_pct, 3),
                "opened_at": opened_at,
                "closed_at": closed_at,
            }

            conn.execute(
                text("""
                    INSERT INTO trades
                    (id, backtest_id, symbol, side, entry_price, exit_price,
                     profit_percent, opened_at, closed_at)
                    VALUES (:id, :backtest_id, :symbol, :side, :entry_price,
                            :exit_price, :profit_percent, :opened_at, :closed_at)
                """),
                trade,
            )

        print(f"📊 Seeded {num_trades} trades for {symbol}")
        total_trades += num_trades

    print(f"✅ Seeded total {total_trades} demo trades across all backtests.")


def downgrade():
    conn = op.get_bind()
    conn.execute(text("DELETE FROM trades WHERE profit_percent IS NOT NULL"))
    print("🧹 Removed seeded trades.")