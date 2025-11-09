import time
from dataclasses import dataclass

@dataclass
class RiskState:
    equity_start: float = 10000.0
    equity_now: float = 10000.0
    day_loss: float = 0.0
    last_trade_ts: float = 0.0

class RiskEngine:
    """
    Enforces simple risk rules:
    - max_drawdown_pct
    - daily_loss_limit_pct
    - position_size_pct (returns suggested stake as % of equity)
    - cooldown_seconds between trades
    """

    def __init__(
        self,
        max_drawdown_pct: float = 20.0,
        daily_loss_limit_pct: float = 5.0,
        position_size_pct: float = 1.0,
        cooldown_seconds: int = 60,
    ):
        self.state = RiskState()
        self.max_dd = max_drawdown_pct
        self.daily = daily_loss_limit_pct
        self.pos = position_size_pct
        self.cooldown = cooldown_seconds

    def update_equity(self, new_equity: float) -> None:
        diff = new_equity - self.state.equity_now
        if diff < 0:
            self.state.day_loss += abs(diff)
        self.state.equity_now = new_equity

    def can_trade(self) -> bool:
        # cooldown
        if time.time() - self.state.last_trade_ts < self.cooldown:
            return False

        # drawdown check
        if (self.state.equity_start - self.state.equity_now) / self.state.equity_start * 100.0 > self.max_dd:
            return False

        # daily loss check
        if self.state.day_loss / self.state.equity_start * 100.0 > self.daily:
            return False

        return True

    def mark_trade(self) -> None:
        self.state.last_trade_ts = time.time()

    def suggested_stake(self) -> float:
        return max(0.5, (self.pos / 100.0) * self.state.equity_now)