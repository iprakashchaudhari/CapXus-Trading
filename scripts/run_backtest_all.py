"""Run offline SMC confirmation paper backtests across exported stock files."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from engine.backtest import run_confirmation_backtest
from engine.confirmation import OHLC


def backtest_file(path: Path, warmup: int = 100, rr: float = 2.0,
                  cost_per_unit: float = 0.0, max_holding_bars: int = 30) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    raw = payload.get("candles", [])
    candles = [OHLC(float(row["open"]), float(row["high"]),
                    float(row["low"]), float(row["close"])) for row in raw]
    result = run_confirmation_backtest(
        candles, warmup=warmup, reward_risk=rr,
        cost_per_unit=cost_per_unit, max_holding_bars=max_holding_bars,
    )
    summary = result["summary"]
    return {
        "symbol": payload.get("underlying", path.stem.split("_")[0]),
        "candles": len(candles),
        "trades": summary["trades"],
        "wins": summary["wins"],
        "losses": summary["losses"],
        "win_rate_pct": summary["win_rate_pct"],
        "net_pnl_points_per_unit": summary["net_pnl"],
        "profit_factor": summary["profit_factor"],
        "max_drawdown_points_per_unit": summary["max_drawdown"],
        "trades_detail": result["trades_detail"],
        "status": "OK",
    }


def run_universe(directory: Path, pattern: str, warmup: int, rr: float,
                 cost_per_unit: float, max_holding_bars: int) -> dict:
    files = sorted(directory.glob(pattern))
    results = []
    errors = []
    for path in files:
        try:
            results.append(backtest_file(path, warmup, rr, cost_per_unit, max_holding_bars))
        except Exception as exc:
            errors.append({"file": path.name, "error": str(exc), "status": "ERROR"})

    traded = [row for row in results if row["trades"] > 0]
    total_trades = sum(row["trades"] for row in results)
    total_net = round(sum(row["net_pnl_points_per_unit"] for row in results), 4)
    total_wins = sum(row["wins"] for row in results)
    total_losses = sum(row["losses"] for row in results)
    return {
        "files_found": len(files),
        "symbols_backtested": len(results),
        "symbols_with_trades": len(traded),
        "errors": errors,
        "aggregate": {
            "trades": total_trades,
            "wins": total_wins,
            "losses": total_losses,
            "win_rate_pct": round(100 * total_wins / total_trades, 2) if total_trades else 0.0,
            "sum_of_per_symbol_net_points_per_unit": total_net,
        },
        "parameters": {
            "warmup_bars": warmup, "reward_risk": rr,
            "cost_per_unit_per_side_price_points": cost_per_unit,
            "max_holding_bars": max_holding_bars,
            "cost_warning": "Default cost is zero; supply a realistic per-unit, per-side estimate for research.",
        },
        "results": results,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "label": "PAPER RESEARCH ONLY — NOT A TRADE SIGNAL OR PROFIT GUARANTEE",
        "limitations": [
            "Underlying futures OHLC proxy only; not option-premium backtesting.",
            "No lot multiplier, expiry/roll, brokerage/taxes or market impact model.",
            "Simplified SMC/ICT confirmation rules; not validated discretionary ICT.",
            "Summed per-symbol price points are not portfolio rupees or investable returns.",
            "No out-of-sample or walk-forward validation is included.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="All-stock offline PAPER backtest (no orders)")
    parser.add_argument("--directory", default="data/historical")
    parser.add_argument("--pattern", default="*_5min.json")
    parser.add_argument("--warmup", type=int, default=100)
    parser.add_argument("--rr", type=float, default=2.0)
    parser.add_argument("--cost-per-unit", type=float, default=0.0,
                        help="Estimated one-side transaction cost in price points per unit")
    parser.add_argument("--max-holding-bars", type=int, default=30)
    parser.add_argument("--output", default="reports/all_stock_backtest.json")
    args = parser.parse_args()
    if args.warmup < 20 or args.rr <= 0 or args.cost_per_unit < 0 or args.max_holding_bars < 1:
        parser.error("Invalid parameters: warmup>=20, rr>0, cost>=0, max-holding-bars>=1 required")
    report = run_universe(Path(args.directory), args.pattern, args.warmup,
                          args.rr, args.cost_per_unit, args.max_holding_bars)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "files_found": report["files_found"],
        "symbols_backtested": report["symbols_backtested"],
        "symbols_with_trades": report["symbols_with_trades"],
        "errors": len(report["errors"]),
        "aggregate": report["aggregate"],
        "parameters": report["parameters"],
        "report_file": str(output),
        "label": report["label"],
        "limitations": report["limitations"],
    }, indent=2, ensure_ascii=False))
    print("PAPER / READ-ONLY MODE — NO ORDERS PLACED.")
    return 0 if not report["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
