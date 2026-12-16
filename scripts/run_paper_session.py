"""One-command GROW MORE paper session: read-only scan + paper ledger update."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from engine.paper_trading import process_scan


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run Kotak Neo read-only scan and update the GROW MORE paper journal")
    parser.add_argument("--capital", type=float, required=True,
                        help="Paper account capital in INR; use the same value every session")
    parser.add_argument("--config", default="config/watchlist.example.json")
    parser.add_argument("--scan", default="reports/latest_scan.json")
    parser.add_argument("--journal", default="reports/paper_trading_journal.json")
    parser.add_argument("--stop-pct", type=float, default=0.20)
    parser.add_argument("--target-r", type=float, default=2.0)
    parser.add_argument("--max-open", type=int, default=5)
    args = parser.parse_args()

    if args.capital <= 0:
        parser.error("--capital must be greater than zero")
    scan_path = Path(args.scan)
    scan_path.parent.mkdir(parents=True, exist_ok=True)
    print("Starting Kotak Neo READ-ONLY scanner. Enter TOTP and MPIN locally when prompted.")
    result = subprocess.run(
        [sys.executable, "-m", "scripts.run_scanner", args.config],
        check=False,
    )
    if result.returncode != 0:
        print("Scanner failed; paper journal was not updated from an old scan.")
        return result.returncode
    try:
        scan = json.loads(scan_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Could not read fresh scanner output: {exc}")
        return 2
    summary = process_scan(scan, capital=args.capital, journal_path=Path(args.journal),
                           stop_pct=args.stop_pct, target_r=args.target_r,
                           max_open_positions=args.max_open)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print("PAPER SIMULATION ONLY — NO BROKER ORDERS OR REAL MONEY.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
