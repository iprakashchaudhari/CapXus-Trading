"""Repeated GROW MORE paper sessions during NSE market hours.

Each cycle launches the existing read-only Kotak scanner and paper ledger updater.
Kotak login currently prompts for TOTP and MPIN on every cycle; this is not an
unattended streaming/WebSocket engine. No broker orders are ever sent.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from datetime import datetime, time as clock_time, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
MARKET_OPEN = clock_time(9, 15)
MARKET_CLOSE = clock_time(15, 30)


def is_market_session(now: datetime) -> bool:
    """Basic weekday/time gate; exchange holidays are not included."""
    local = now.astimezone(IST)
    return local.weekday() < 5 and MARKET_OPEN <= local.time().replace(tzinfo=None) <= MARKET_CLOSE


def seconds_until_next_open(now: datetime) -> int:
    """Seconds until the next weekday 09:15 IST (holiday calendar not included)."""
    local = now.astimezone(IST)
    next_day = local.date()
    if local.time().replace(tzinfo=None) >= MARKET_OPEN:
        next_day += timedelta(days=1)
    while next_day.weekday() >= 5:
        next_day += timedelta(days=1)
    target = datetime.combine(next_day, MARKET_OPEN, tzinfo=IST)
    return max(1, int((target - local).total_seconds()))


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Repeated NSE-hours Kotak read-only scans + GROW MORE paper simulation")
    parser.add_argument("--capital", type=float, required=True)
    parser.add_argument("--config", default="config/watchlist.example.json")
    parser.add_argument("--interval-minutes", type=float, default=15.0,
                        help="Wait after each completed scan; minimum 5 minutes")
    parser.add_argument("--run-once", action="store_true",
                        help="Run one cycle immediately, without the market-hours gate")
    args = parser.parse_args()
    if args.capital <= 0:
        parser.error("--capital must be greater than zero")
    if args.interval_minutes < 5 or args.interval_minutes > 240:
        parser.error("--interval-minutes must be between 5 and 240")

    command = [
        sys.executable, "-m", "scripts.run_paper_session",
        "--capital", str(args.capital), "--config", args.config,
    ]
    print("CAPXUS TRADING — REPEATED PAPER MODE ONLY")
    print("No live orders. TOTP and MPIN will be requested locally for every cycle.")
    print("Keep Termux open; Android may stop background processes.")

    while True:
        now = datetime.now(IST)
        if not args.run_once and not is_market_session(now):
            wait = seconds_until_next_open(now)
            print(f"Outside weekday market hours. Sleeping about {wait // 60} minutes.")
            time.sleep(wait)
            continue

        print(f"\\nPaper scan cycle started: {now.isoformat()}", flush=True)
        result = subprocess.run(command, check=False)
        print(f"Cycle finished with exit code {result.returncode}.", flush=True)
        if args.run_once:
            return result.returncode
        print(f"Next cycle in {args.interval_minutes:g} minutes. "
              "Complete TOTP/MPIN prompts locally when asked.", flush=True)
        time.sleep(args.interval_minutes * 60)


if __name__ == "__main__":
    raise SystemExit(main())
