"""Candle-by-candle historical paper backtest.

Signals are evaluated only on closed candles; entries occur at the next
candle open. If stop and target are both touched in one candle, stop is
assumed first. Simplified research only, not a trade signal.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable

from engine.confirmation import OHLC, confirmation_report
from engine.smc_ict import Candle


@dataclass(frozen=True)
class BacktestTrade:
    direction: str
    signal_index: int
    entry_index: int
    exit_index: int
    entry: float
    stop: float
    target: float
    exit: float
    gross_pnl: float
    costs: float
    net_pnl: float
    exit_reason: str


def summarize_trades(trades: list[dict]) -> dict:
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
        "net_pnl": round(sum(pnls), 4),
        "profit_factor": round(gross_profit / gross_loss, 3) if gross_loss else None,
        "max_drawdown": round(max_drawdown, 4),
        "label": "HISTORICAL PAPER SUMMARY — NOT A PERFORMANCE PROMISE",
    }


def run_confirmation_backtest(candles: Iterable[OHLC], warmup: int = 100,
                              reward_risk: float = 2.0, cost_per_unit: float = 0.0,
                              max_holding_bars: int = 30, lookback: int = 50,
                              start_index: int | None = None) -> dict:
    """No-lookahead long/short proxy using next-open entries and stop-first exits."""
    bars = tuple(candles)
    if warmup < 20 or len(bars) <= warmup + 1:
        raise ValueError("Need more candles than warmup + 1; warmup must be >= 20")
    if reward_risk <= 0 or cost_per_unit < 0 or max_holding_bars < 1:
        raise ValueError("Invalid reward_risk, cost_per_unit or max_holding_bars")

    if start_index is not None and start_index < warmup:
        raise ValueError("start_index must be >= warmup")
    if start_index is not None and start_index >= len(bars) - 1:
        raise ValueError("start_index must leave at least one entry candle")

    trades: list[BacktestTrade] = []
    i = max(warmup, start_index or warmup)
    while i < len(bars) - 1:
        history = bars[:i + 1]
        compact = [Candle(x.high, x.low, x.close) for x in history]
        report = confirmation_report(compact, lookback=min(lookback, len(compact)),
                                     ohlc_candles=history)
        candidate = report.get("candidate")
        structure = report.get("market_structure", {})
        if candidate not in ("BULLISH_RESEARCH_CANDIDATE", "BEARISH_RESEARCH_CANDIDATE"):
            i += 1
            continue

        direction = "LONG" if candidate.startswith("BULLISH") else "SHORT"
        entry_index = i + 1
        entry = bars[entry_index].open
        swing = structure.get("last_swing_low" if direction == "LONG" else "last_swing_high")
        if swing is None:
            i += 1
            continue
        stop = float(swing)
        risk = entry - stop if direction == "LONG" else stop - entry
        if risk <= 0:
            i += 1
            continue
        target = entry + reward_risk * risk if direction == "LONG" else entry - reward_risk * risk

        exit_index = min(len(bars) - 1, entry_index + max_holding_bars - 1)
        exit_price, reason = bars[exit_index].close, "TIME_EXIT"
        for j in range(entry_index, exit_index + 1):
            bar = bars[j]
            hit_stop = bar.low <= stop if direction == "LONG" else bar.high >= stop
            hit_target = bar.high >= target if direction == "LONG" else bar.low <= target
            if hit_stop:
                exit_index, exit_price, reason = j, stop, "STOP"
                break
            if hit_target:
                exit_index, exit_price, reason = j, target, "TARGET"
                break

        gross = exit_price - entry if direction == "LONG" else entry - exit_price
        costs = cost_per_unit * 2
        trades.append(BacktestTrade(direction, i, entry_index, exit_index, entry,
                                    stop, target, exit_price, gross, costs,
                                    gross - costs, reason))
        i = exit_index + 1

    rows = [asdict(t) | {"pnl": t.net_pnl} for t in trades]
    return {
        "status": "OK",
        "method": "closed-candle signal / next-open entry / stop-first intrabar handling",
        "warmup_bars": warmup, "reward_risk": reward_risk,
        "cost_per_unit_per_side": cost_per_unit,
        "trades_detail": rows, "summary": summarize_trades(rows),
        "label": "HISTORICAL PAPER BACKTEST — NOT A TRADE SIGNAL OR PROFIT GUARANTEE",
    }
