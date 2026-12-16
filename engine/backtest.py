"""Small transparent backtest primitives; results are not predictive."""
from __future__ import annotations


def summarize_trades(trades: list[dict]) -> dict:
    """Summarize precomputed paper trades with pnl and risk units (R)."""
    pnls = [float(t["pnl"]) for t in trades]
    wins = sum(p > 0 for p in pnls)
    losses = sum(p < 0 for p in pnls)
    gross_profit = sum(p for p in pnls if p > 0)
    gross_loss = abs(sum(p for p in pnls if p < 0))
    equity = peak = 0.0
    max_drawdown = 0.0
    for pnl in pnls:
        equity += pnl
        peak = max(peak, equity)
        max_drawdown = max(max_drawdown, peak - equity)
    return {
        "trades": len(pnls), "wins": wins, "losses": losses,
        "win_rate_pct": round(100 * wins / len(pnls), 2) if pnls else 0.0,
        "net_pnl": round(sum(pnls), 2),
        "profit_factor": round(gross_profit / gross_loss, 3) if gross_loss else None,
        "max_drawdown": round(max_drawdown, 2),
        "label": "HISTORICAL PAPER SUMMARY — NOT A PERFORMANCE PROMISE",
    }
