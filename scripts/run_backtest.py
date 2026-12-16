"""Run an offline SMC confirmation backtest from chronological OHLC JSON."""
import argparse
import json
from pathlib import Path

from engine.backtest import run_confirmation_backtest
from engine.confirmation import OHLC


def main():
    parser = argparse.ArgumentParser(description="Offline PAPER historical backtest")
    parser.add_argument("file", help="JSON list of OHLC candle objects")
    parser.add_argument("--warmup", type=int, default=100)
    parser.add_argument("--rr", type=float, default=2.0)
    parser.add_argument("--cost-per-unit", type=float, default=0.0,
                        help="Estimated one-side cost in price points per unit")
    parser.add_argument("--max-holding-bars", type=int, default=30)
    args = parser.parse_args()
    try:
        raw = json.loads(Path(args.file).read_text(encoding="utf-8"))
        if not isinstance(raw, list):
            raise ValueError("Input must be a JSON list of OHLC objects")
        candles = [OHLC(float(x["open"]), float(x["high"]), float(x["low"]), float(x["close"])) for x in raw]
        result = run_confirmation_backtest(candles, warmup=args.warmup,
            reward_risk=args.rr, cost_per_unit=args.cost_per_unit,
            max_holding_bars=args.max_holding_bars)
        print(json.dumps(result, indent=2))
        return 0
    except Exception as exc:
        print("BACKTEST ERROR:", str(exc))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
