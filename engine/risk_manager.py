"""Pre-trade safety checks for WHITE KNIGHT CAPITAL / GROW MORE.

This module is deliberately paper-trading-only. It does not place broker orders.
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
    DAILY_LOSS_FRACTION = Decimal("0.10")

    def max_deployment(self, available_capital: Decimal) -> Decimal:
        capital = Decimal(str(available_capital))
        if capital < 0:
            raise ValueError("available_capital cannot be negative")
        return min(capital * self.ALLOCATION_FRACTION, self.MAX_DEPLOYMENT)

    def check_entry(
        self,
        *,
        mode: TradingMode,
        available_capital: Decimal,
        proposed_deployment: Decimal,
        daily_start_equity: Decimal,
        current_equity: Decimal,
        per_trade_loss_limit_defined: bool = False,
        stop_loss_defined: bool = False,
    ) -> RiskDecision:
        ceiling = self.max_deployment(available_capital)
        deployment = Decimal(str(proposed_deployment))
        start = Decimal(str(daily_start_equity))
        current = Decimal(str(current_equity))

        def reject(reason: str) -> RiskDecision:
            return RiskDecision(False, reason, ceiling)

        if mode != TradingMode.PAPER:
            return reject("LIVE mode is disabled in this build.")
        if deployment <= 0:
            return reject("Proposed deployment must be greater than zero.")
        if deployment > ceiling:
            return reject("Deployment exceeds the 80% allocation / ₹10,00,000 cap.")
        if start <= 0:
            return reject("Daily starting equity must be greater than zero.")
        if current <= 0:
            return reject("Current equity must be greater than zero.")
        daily_loss = max(Decimal("0"), (start - current) / start)
        if daily_loss >= self.DAILY_LOSS_FRACTION:
            return reject("Daily loss limit reached; block new entries.")
        if not per_trade_loss_limit_defined:
            return reject("Per-trade loss limit is not precisely defined.")
        if not stop_loss_defined:
            return reject("A valid stop-loss price is required.")
        return RiskDecision(True, "Paper-trading risk checks passed.", ceiling)
