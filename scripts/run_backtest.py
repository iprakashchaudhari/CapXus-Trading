"""Offline summary of a JSON list of already simulated paper trades."""
import json
import sys
from pathlib import Path

from engine.backtest import summarize_trades


def main():
    if len(sys.argv) != 2:
        print("Usage: python -m scripts.run_backtest path/to/paper_trades.json")
        return 2
    path = Path(sys.argv[1])
    try:
        trades = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(trades, list) or any(not isinstance(x, dict) or "pnl" not in x for x in trades):
            raise ValueError("JSON must be a list of objects, each containing numeric pnl.")
        print(json.dumps(summarize_trades(trades), indent=2))
        return 0
    except Exception as exc:
        print("BACKTEST INPUT ERROR:", exc)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
