"""Paper-only risk controls for WHITE KNIGHT CAPITAL / GROW MORE.

Percentages are calculated on the trading allocation, not total account equity:
- Trading allocation: min(80% of account capital, ₹10,00,000)
- Per-trade stop-loss budget: 3% of the capital deployed in that trade
- Hard maximum loss per trade: 5% of that trade's deployed capital
- Daily loss lock: 10% of the trading allocation
No broker orders are placed by this module.
"""
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum


class TradingMode(str, Enum):
    PAPER = "PAPER"
    LIVE = "LIVE"


@dataclass(frozen=True)
class RiskDecision:
    allowed: bool
    reason: str
    max_deployment: Decimal


class RiskManager:
    MAX_DEPLOYMENT = Decimal("1000000")
    ALLOCATION_FRACTION = Decimal("0.80")
    PER_TRADE_STOP_FRACTION = Decimal("0.03")
    PER_TRADE_MAX_LOSS_FRACTION = Decimal("0.05")
    DAILY_LOSS_FRACTION = Decimal("0.10")

    def max_deployment(self, available_capital: Decimal) -> Decimal:
        capital = Decimal(str(available_capital))
        if capital < 0:
            raise ValueError("available_capital cannot be negative")
        return min(capital * self.ALLOCATION_FRACTION, self.MAX_DEPLOYMENT)

    def per_trade_stop_budget(self, trade_deployment: Decimal) -> Decimal:
        deployment = Decimal(str(trade_deployment))
        if deployment < 0:
            raise ValueError("trade_deployment cannot be negative")
        return deployment * self.PER_TRADE_STOP_FRACTION

    def per_trade_max_loss(self, trade_deployment: Decimal) -> Decimal:
        deployment = Decimal(str(trade_deployment))
        if deployment < 0:
            raise ValueError("trade_deployment cannot be negative")
        return deployment * self.PER_TRADE_MAX_LOSS_FRACTION

    def daily_loss_limit(self, available_capital: Decimal) -> Decimal:
        return self.max_deployment(available_capital) * self.DAILY_LOSS_FRACTION

    def check_entry(
        self,
        *,
        mode: TradingMode,
        available_capital: Decimal,
        proposed_deployment: Decimal,
        daily_loss_so_far: Decimal,
        proposed_stop_loss_amount: Decimal,
        stop_loss_defined: bool = True,
    ) -> RiskDecision:
        ceiling = self.max_deployment(available_capital)
        deployment = Decimal(str(proposed_deployment))
        daily_loss = Decimal(str(daily_loss_so_far))
        stop_loss = Decimal(str(proposed_stop_loss_amount))

        def reject(reason: str) -> RiskDecision:
            return RiskDecision(False, reason, ceiling)

        if mode != TradingMode.PAPER:
            return reject("LIVE mode is disabled in this build.")
        if deployment <= 0:
            return reject("Proposed deployment must be greater than zero.")
        if deployment > ceiling:
            return reject("Deployment exceeds the 80% allocation / ₹10,00,000 cap.")
        if daily_loss < 0:
            return reject("Daily loss cannot be negative.")
        if daily_loss >= self.daily_loss_limit(available_capital):
            return reject("Daily loss limit reached; block new entries.")
        if not stop_loss_defined or stop_loss <= 0:
            return reject("A valid stop-loss amount is required.")
        if stop_loss > self.per_trade_max_loss(deployment):
            return reject("Proposed stop-loss exceeds the 5% per-trade maximum loss.")
        if stop_loss > self.per_trade_stop_budget(deployment):
            return reject("Proposed stop-loss exceeds the configured 3% stop-loss budget.")
        return RiskDecision(True, "Paper-trading risk checks passed.", ceiling)
