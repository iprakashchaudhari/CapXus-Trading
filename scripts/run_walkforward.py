"""Chronological train/test validation across exported stock futures candles.

The test window uses only candles after the split while retaining earlier bars
as indicator warm-up. Results remain simplified PAPER research, not option P&L.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from datetime import datetime, timezone

from engine.backtest import run_confirmation_backtest, summarize_trades
from engine.confirmation import OHLC


def load_bars(path: Path) -> tuple[dict, list[OHLC]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    rows = payload.get("candles")
    if not isinstance(rows, list):
        raise ValueError("missing candles array")
    bars = [OHLC(float(x["open"]), float(x["high"]), float(x["low"]), float(x["close"]))
            for x in rows]
    if len(bars) < 50:
        raise ValueError("fewer than 50 candles")
    return payload, bars


def run_walk_forward_file(path: Path, warmup: int, split_ratio: float,
                          rr: float, cost: float, max_holding_bars: int) -> dict:
    payload, bars = load_bars(path)
    split = int(len(bars) * split_ratio)
    if split <= warmup or len(bars) - split < 2:
        raise ValueError("not enough candles on both sides of split")
    train = run_confirmation_backtest(
        bars[:split], warmup=warmup, reward_risk=rr,
        cost_per_unit=cost, max_holding_bars=max_holding_bars)
    test = run_confirmation_backtest(
        bars, warmup=warmup, reward_risk=rr, cost_per_unit=cost,
        max_holding_bars=max_holding_bars, start_index=split)
    return {
        "symbol": payload.get("underlying", path.stem.split("_")[0]),
        "candles": len(bars), "split_index": split,
        "train": train["summary"], "test": test["summary"],
        "test_trades": test["trades_detail"], "status": "OK",
    }


def run_universe(directory: Path, pattern: str, warmup: int, split_ratio: float,
                 rr: float, cost: float, max_holding_bars: int,
                 min_test_trades: int) -> dict:
    files = sorted(directory.glob(pattern))
    results, errors = [], []
    for path in files:
        try:
            results.append(run_walk_forward_file(
                path, warmup, split_ratio, rr, cost, max_holding_bars))
        except Exception as exc:
            errors.append({"file": path.name, "error": str(exc), "status": "ERROR"})
    eligible = [x for x in results if x["test"]["trades"] >= min_test_trades]
    def aggregate(rows: list[dict]) -> dict:
        trades = [t for row in rows for t in row["test_trades"]]
        return summarize_trades(trades)
    return {
        "files_found": len(files), "symbols_tested": len(results),
        "errors": errors, "symbols_meeting_minimum_test_trades": len(eligible),
        "minimum_test_trades": min_test_trades,
        "test_aggregate_all_symbols": aggregate(results),
        "test_aggregate_eligible_symbols": aggregate(eligible),
        "top_test_symbols": sorted(
            eligible, key=lambda x: x["test"]["net_pnl"], reverse=True)[:10],
        "bottom_test_symbols": sorted(
            eligible, key=lambda x: x["test"]["net_pnl"])[:10],
        "parameters": {
            "warmup_bars": warmup, "train_ratio": split_ratio,
            "test_ratio": round(1 - split_ratio, 4), "reward_risk": rr,
            "cost_per_unit_per_side_price_points": cost,
            "max_holding_bars": max_holding_bars,
        },
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "label": "OUT-OF-SAMPLE PAPER RESEARCH — NOT A TRADE SIGNAL",
        "limitations": [
            "Underlying futures OHLC only; not option-premium simulation.",
            "No expiry roll, lot multiplier, taxes, brokerage schedule or market impact model.",
            "Cost is a user-supplied per-unit price-point estimate, not a broker fee calculator.",
            "One chronological split is not repeated walk-forward validation.",
            "Simplified SMC/ICT proxy; no profitability or live-performance claim.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Chronological all-stock out-of-sample PAPER test")
    parser.add_argument("--directory", default="data/historical")
    parser.add_argument("--pattern", default="*_5min.json")
    parser.add_argument("--warmup", type=int, default=100)
    parser.add_argument("--train-ratio", type=float, default=0.70)
    parser.add_argument("--rr", type=float, default=2.0)
    parser.add_argument("--cost-per-unit", type=float, default=0.0)
    parser.add_argument("--max-holding-bars", type=int, default=30)
    parser.add_argument("--min-test-trades", type=int, default=10)
    parser.add_argument("--output", default="reports/walk_forward_backtest.json")
    args = parser.parse_args()
    if (args.warmup < 20 or not 0.5 <= args.train_ratio <= 0.9 or
            args.rr <= 0 or args.cost_per_unit < 0 or
            args.max_holding_bars < 1 or args.min_test_trades < 1):
        parser.error("Invalid parameters: warmup>=20, train-ratio 0.5..0.9, rr>0, cost>=0, max-holding>=1, min-test-trades>=1")
    report = run_universe(Path(args.directory), args.pattern, args.warmup,
                          args.train_ratio, args.rr, args.cost_per_unit,
                          args.max_holding_bars, args.min_test_trades)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "files_found": report["files_found"],
        "symbols_tested": report["symbols_tested"],
        "errors": len(report["errors"]),
        "symbols_meeting_minimum_test_trades": report["symbols_meeting_minimum_test_trades"],
        "test_aggregate_all_symbols": report["test_aggregate_all_symbols"],
        "test_aggregate_eligible_symbols": report["test_aggregate_eligible_symbols"],
        "top_test_symbols": report["top_test_symbols"],
        "bottom_test_symbols": report["bottom_test_symbols"],
        "report_file": str(output), "label": report["label"],
        "limitations": report["limitations"],
    }, indent=2, ensure_ascii=False))
    print("PAPER / READ-ONLY MODE — NO ORDERS PLACED.")
    return 0 if not report["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
