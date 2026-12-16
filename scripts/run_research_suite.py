"""Run the offline, quality-gated GROW MORE research suite.

This combines historical-data validation, in-sample paper backtesting and a
chronological held-out test. It never connects to a broker or places orders.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from scripts.run_backtest_all import run_universe as run_backtests
from scripts.run_walkforward import run_universe as run_walkforward
from scripts.validate_history import validate_directory


def run_suite(directory: Path, pattern: str = "*_5min.json", warmup: int = 100,
              train_ratio: float = 0.70, rr: float = 2.0,
              cost_per_unit: float = 0.0, max_holding_bars: int = 30,
              min_test_trades: int = 10) -> dict:
    """Validate first; refuse performance analysis when files are invalid."""
    validation = validate_directory(directory, pattern)
    base = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "data_validation": validation,
        "label": "PAPER RESEARCH ONLY — NOT A TRADE SIGNAL OR PROFIT GUARANTEE",
        "execution_mode": "OFFLINE_ONLY_NO_BROKER_NO_ORDERS",
    }
    if validation["files_checked"] == 0:
        return {**base, "status": "BLOCKED", "reason": "No historical files matched the requested pattern.",
                "backtest": None, "walk_forward": None}
    if validation["invalid_files"]:
        return {**base, "status": "BLOCKED",
                "reason": "Historical data validation failed; fix invalid files before backtesting.",
                "backtest": None, "walk_forward": None}

    backtest = run_backtests(directory, pattern, warmup, rr, cost_per_unit, max_holding_bars)
    walk_forward = run_walkforward(directory, pattern, warmup, train_ratio, rr,
                                   cost_per_unit, max_holding_bars, min_test_trades)
    errors = len(backtest["errors"]) + len(walk_forward["errors"])
    return {
        **base,
        "status": "COMPLETED_WITH_ERRORS" if errors else "COMPLETED",
        "backtest": backtest,
        "walk_forward": walk_forward,
        "limitations": [
            "Backtests use underlying futures OHLC, not option premiums or rupee P&L.",
            "Costs are only the user-supplied per-unit price-point estimate; this is not a broker fee model.",
            "SMC/ICT rules are simplified research proxies, not discretionary ICT.",
            "A single chronological holdout is not repeated walk-forward validation.",
            "Historical results do not guarantee future or live performance.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Quality-gated offline GROW MORE research: validate + backtest + held-out test")
    parser.add_argument("--directory", default="data/historical")
    parser.add_argument("--pattern", default="*_5min.json")
    parser.add_argument("--warmup", type=int, default=100)
    parser.add_argument("--train-ratio", type=float, default=0.70)
    parser.add_argument("--rr", type=float, default=2.0)
    parser.add_argument("--cost-per-unit", type=float, default=0.0,
                        help="Estimated one-side cost in underlying price points per unit")
    parser.add_argument("--max-holding-bars", type=int, default=30)
    parser.add_argument("--min-test-trades", type=int, default=10)
    parser.add_argument("--output", default="reports/grow_more_research_suite.json")
    args = parser.parse_args()
    if (args.warmup < 20 or not 0.5 <= args.train_ratio <= 0.9 or args.rr <= 0 or
            args.cost_per_unit < 0 or args.max_holding_bars < 1 or args.min_test_trades < 1):
        parser.error("Invalid parameters: warmup>=20, train-ratio 0.5..0.9, rr>0, cost>=0, max-holding>=1, min-test-trades>=1")
    report = run_suite(Path(args.directory), args.pattern, args.warmup,
                       args.train_ratio, args.rr, args.cost_per_unit,
                       args.max_holding_bars, args.min_test_trades)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "files_checked": report["data_validation"]["files_checked"],
        "valid_files": report["data_validation"]["valid_files"],
        "invalid_files": report["data_validation"]["invalid_files"],
        "backtest": report["backtest"]["aggregate"] if report["backtest"] else None,
        "walk_forward_test": report["walk_forward"]["test_aggregate_all_symbols"] if report["walk_forward"] else None,
        "report_file": str(output),
        "label": report["label"],
    }, indent=2, ensure_ascii=False))
    print("PAPER / READ-ONLY MODE — NO ORDERS PLACED.")
    return 0 if report["status"] == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
