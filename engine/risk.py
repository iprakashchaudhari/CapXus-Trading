"""Capital and risk calculations for planning/paper research only."""
from dataclasses import dataclass


@dataclass(frozen=True)
class RiskPlan:
    account_capital: float
    permitted_allocation: float
    trade_risk_budget: float
    daily_loss_lock: float


def build_risk_plan(account_capital: float, allocation_pct: float = 0.80,
                    allocation_cap: float = 1_000_000.0,
                    trade_risk_pct: float = 0.03,
                    daily_loss_pct: float = 0.10,
                    trade_deployment: float = 0.0) -> RiskPlan:
    if account_capital <= 0:
        raise ValueError("account_capital must be positive")
    if not 0 < allocation_pct <= 1:
        raise ValueError("allocation_pct must be in (0, 1]")
    if allocation_cap <= 0:
        raise ValueError("allocation_cap must be positive")
    if not 0 < trade_risk_pct <= 0.05:
        raise ValueError("trade_risk_pct must be in (0, 5%]")
    if not 0 < daily_loss_pct <= 0.10:
        raise ValueError("daily_loss_pct must be in (0, 10%]")
    if trade_deployment < 0:
        raise ValueError("trade_deployment cannot be negative")
    allocation = min(account_capital * allocation_pct, allocation_cap)
    if trade_deployment > allocation:
        raise ValueError("trade_deployment cannot exceed permitted allocation")
    return RiskPlan(account_capital, allocation, trade_deployment * trade_risk_pct,
                    allocation * daily_loss_pct)


def position_size_by_risk(risk_amount: float, entry_price: float,
                           stop_price: float, lot_size: int = 1) -> int:
    """Return whole lots based on underlying price distance; paper estimate only."""
    if risk_amount <= 0 or entry_price <= 0 or stop_price <= 0 or lot_size <= 0:
        raise ValueError("Risk, prices and lot_size must be positive")
    per_unit_risk = abs(entry_price - stop_price)
    if per_unit_risk == 0:
        raise ValueError("entry_price and stop_price cannot be equal")
    units = int(risk_amount // per_unit_risk)
    return (units // lot_size) * lot_size


def daily_loss_locked(realized_loss: float, permitted_allocation: float,
                      daily_loss_pct: float = 0.10) -> bool:
    if realized_loss < 0 or permitted_allocation <= 0 or not 0 < daily_loss_pct <= 0.10:
        raise ValueError("Invalid daily loss inputs")
    return realized_loss >= permitted_allocation * daily_loss_pct
