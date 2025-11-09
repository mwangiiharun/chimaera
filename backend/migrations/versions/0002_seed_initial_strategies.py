"""Seed initial realistic trading strategies for production demo."""

from alembic import op
from sqlalchemy.sql import text
from datetime import datetime
import uuid
import json

# Revision identifiers, used by Alembic.
revision = "0002_seed_initial_strategies"
down_revision = "0001_create_core_tables"
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()

    # Check if strategies already exist
    count = conn.execute(text("SELECT COUNT(*) FROM strategies")).scalar()
    if count and count > 0:
        print("✅ Strategies already exist — skipping seed.")
        return

    now = datetime.utcnow()
    strategies = [
        {
            "id": str(uuid.uuid4()),
            "name": "Momentum Rider R_50",
            "description": "EMA(9,21) crossover strategy for R_50. Trades momentum bursts with 2:1 RR.",
            "symbol": "R_50",
            "timeframe": "1m",
            "graph": {
                "nodes": [
                    {"id": "ema9", "type": "indicator", "params": {"period": 9}},
                    {"id": "ema21", "type": "indicator", "params": {"period": 21}},
                    {"id": "signal", "type": "logic", "params": {"rule": "ema9 > ema21"}},
                ],
                "edges": [["ema9", "signal"], ["ema21", "signal"]],
            },
            "created_at": now,
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Volatility Breakout R_75",
            "description": "Detects volatility expansion on R_75 via ATR and Bollinger bands.",
            "symbol": "R_75",
            "timeframe": "5m",
            "graph": {
                "nodes": [
                    {"id": "atr", "type": "indicator", "params": {"period": 14}},
                    {"id": "bands", "type": "indicator", "params": {"mult": 2.5}},
                    {"id": "trigger", "type": "logic", "params": {"rule": "breakout"}},
                ],
                "edges": [["atr", "trigger"], ["bands", "trigger"]],
            },
            "created_at": now,
        },
        {
            "id": str(uuid.uuid4()),
            "name": "AI Adaptive RLS R_100",
            "description": "Chimaera learning engine strategy — pure online reinforcement model.",
            "symbol": "R_100",
            "timeframe": "tick",
            "graph": {
                "engine": "RLS",
                "config": {"window": 256, "buy": 0.0002, "sell": -0.0002},
            },
            "created_at": now,
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Mean Reversion R_25",
            "description": "RSI-based short-term reversion strategy. Trades extremes with trailing stop.",
            "symbol": "R_25",
            "timeframe": "2m",
            "graph": {
                "nodes": [
                    {"id": "rsi", "type": "indicator", "params": {"period": 14}},
                    {"id": "logic", "type": "logic", "params": {"rule": "rsi > 70 or rsi < 30"}},
                ],
                "edges": [["rsi", "logic"]],
            },
            "created_at": now,
        },
    ]

    for strat in strategies:
        strat["graph"] = json.dumps(strat["graph"])
        conn.execute(
            text("""
                INSERT INTO strategies
                (id, name, description, symbol, timeframe, graph, created_at)
                VALUES (:id, :name, :description, :symbol, :timeframe, CAST(:graph AS JSONB), :created_at)
            """),
            strat,
        )

    print(f"🌱 Seeded {len(strategies)} strategies.")


def downgrade():
    conn = op.get_bind()
    conn.execute(
        text(
            """
            DELETE FROM strategies
            WHERE name IN (
                'Momentum Rider R_50',
                'Volatility Breakout R_75',
                'AI Adaptive RLS R_100',
                'Mean Reversion R_25'
            )
            """
        )
    )
    print("🧹 Removed seeded strategies.")