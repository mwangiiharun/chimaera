"""Create core tables for Chimaera AI Trader."""

from alembic import op
import sqlalchemy as sa
from datetime import datetime

# --- Revision identifiers ---
revision = "0001_create_core_tables"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # === Strategies ===
    op.create_table(
        "strategies",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("symbol", sa.String(50), nullable=False, default="R_50"),
        sa.Column("timeframe", sa.String(20), nullable=False, default="1m"),
        sa.Column("graph", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), default=datetime.utcnow, nullable=False),
    )

    # === Backtests ===
    op.create_table(
        "backtests",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column("strategy_id", sa.UUID(), sa.ForeignKey("strategies.id", ondelete="CASCADE")),
        sa.Column("symbol", sa.String(50), nullable=False),
        sa.Column("timeframe", sa.String(50), nullable=False),
        sa.Column("profit_percent", sa.Float(), nullable=True),
        sa.Column("sharpe_ratio", sa.Float(), nullable=True),
        sa.Column("status", sa.String(50), default="PENDING", nullable=False),
        sa.Column("created_at", sa.DateTime(), default=datetime.utcnow, nullable=False),
    )

    # === Runs ===
    op.create_table(
        "runs",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column("strategy_id", sa.UUID(), sa.ForeignKey("strategies.id", ondelete="CASCADE")),
        sa.Column("symbol", sa.String(50), nullable=False),
        sa.Column("status", sa.String(50), default="RUNNING"),
        sa.Column("profit_today_pct", sa.Float(), nullable=True),
        sa.Column("win_rate", sa.Float(), nullable=True),
        sa.Column("active_positions", sa.Integer(), nullable=True),
        sa.Column("risk_summary", sa.JSON(), nullable=True),
        sa.Column("started_at", sa.DateTime(), default=datetime.utcnow),
        sa.Column("updated_at", sa.DateTime(), default=datetime.utcnow),
    )

    # === Trades ===
    op.create_table(
        "trades",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column("backtest_id", sa.UUID(), sa.ForeignKey("backtests.id", ondelete="CASCADE"), nullable=True),
        sa.Column("run_id", sa.UUID(), sa.ForeignKey("runs.id", ondelete="CASCADE"), nullable=True),
        sa.Column("symbol", sa.String(50), nullable=False),
        sa.Column("side", sa.String(10), nullable=False),  # BUY / SELL
        sa.Column("entry_price", sa.Float(), nullable=False),
        sa.Column("exit_price", sa.Float(), nullable=True),
        sa.Column("profit_percent", sa.Float(), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("is_demo", sa.Boolean(), default=True),
        sa.Column("opened_at", sa.DateTime(), default=datetime.utcnow),
        sa.Column("closed_at", sa.DateTime(), nullable=True),
    )

    # ✅ Add check constraint: trade must belong to at least one context
    op.create_check_constraint(
        "ck_trades_backtest_or_run",
        "trades",
        "backtest_id IS NOT NULL OR run_id IS NOT NULL",
    )

    # === Risk Policies ===
    op.create_table(
        "risk_policies",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column("name", sa.String(50), nullable=False),
        sa.Column("max_drawdown_pct", sa.Float(), nullable=False),
        sa.Column("daily_loss_limit_pct", sa.Float(), nullable=False),
        sa.Column("position_size_pct", sa.Float(), nullable=False),
        sa.Column("cooldown_seconds", sa.Integer(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), default=datetime.utcnow, nullable=False),
    )

    # === Indexes for speed ===
    op.create_index("ix_backtests_strategy_id", "backtests", ["strategy_id"])
    op.create_index("ix_runs_strategy_id", "runs", ["strategy_id"])
    op.create_index("ix_trades_backtest_id", "trades", ["backtest_id"])
    op.create_index("ix_trades_run_id", "trades", ["run_id"])

    print("✅ Created base schema: strategies, backtests, runs, trades, risk_policies.")


def downgrade():
    op.drop_table("risk_policies")
    op.drop_table("trades")
    op.drop_table("runs")
    op.drop_table("backtests")
    op.drop_table("strategies")
    print("🧹 Dropped base schema tables.")