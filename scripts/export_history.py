"""Export read-only Kotak Neo FUTSTK candles for offline paper backtests.

Downloads one futures contract per stock underlying. Existing files are skipped
unless --force is supplied. No order endpoints are used.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from engine.kotak_rest import KotakREST
from scripts.run_scanner import IST, load_fno_rows, select_underlyings


def date_range_for_days(today, days: int) -> tuple[str, str]:
    """Return an inclusive calendar-date window containing exactly `days` dates."""
    if days < 1:
        raise ValueError("days must be at least 1")
    return (today - timedelta(days=days - 1)).isoformat(), today.isoformat()


def parse_candles(raw: list) -> list[dict]:
    """Convert Kotak [timestamp, open, high, low, close, volume, ...] rows."""
    result = []
    for row in raw:
        if not isinstance(row, (list, tuple)) or len(row) < 5:
            continue
        try:
            candle = {
                "timestamp": str(row[0]),
                "open": float(row[1]),
                "high": float(row[2]),
                "low": float(row[3]),
                "close": float(row[4]),
            }
            if len(row) > 5 and row[5] not in (None, ""):
                candle["volume"] = float(row[5])
            if not all(candle[k] == candle[k] for k in ("open", "high", "low", "close")):
                continue
            if candle["high"] < max(candle["open"], candle["close"], candle["low"]):
                continue
            if candle["low"] > min(candle["open"], candle["close"], candle["high"]):
                continue
            result.append(candle)
        except (TypeError, ValueError, OverflowError):
            continue
    return result


def choose_futures(rows: list[dict]) -> dict[str, dict]:
    """Choose nearest non-expired FUTSTK contract for each underlying."""
    choices: dict[str, dict] = {}
    for row in rows:
        if row.get("kind") != "FUTSTK":
            continue
        current = choices.get(row["underlying"])
        if current is None or row["expiry"] < current["expiry"]:
            choices[row["underlying"]] = row
    return choices


def export_history(broker: KotakREST, futures: dict[str, dict], symbols: list[str],
                   start_date: str, end_date: str, interval: str,
                   output_dir: Path, force: bool = False) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    report = []
    for symbol in symbols:
        future = futures.get(symbol)
        if not future:
            report.append({"underlying": symbol, "status": "NO_FUTURE_CONTRACT"})
            continue
        destination = output_dir / f"{symbol}_{interval}.json"
        if destination.exists() and not force:
            report.append({"underlying": symbol, "status": "SKIPPED_EXISTS",
                           "file": str(destination)})
            continue
        try:
            raw = broker.historical_candles(
                future["token"], from_date=start_date, to_date=end_date,
                interval=interval, exchange="nse_fo",
            )
            candles = parse_candles(raw)
            if not candles:
                report.append({"underlying": symbol, "status": "NO_VALID_CANDLES"})
                continue
            payload = {
                "underlying": symbol,
                "instrument": future["symbol"],
                "expiry": future["expiry"],
                "exchange": "nse_fo",
                "interval": interval,
                "from_date": start_date,
                "to_date": end_date,
                "candles_count": len(candles),
                "data_type": "FUTURES_UNDERLYING_OHLC_NOT_OPTION_PREMIUM",
                "label": "HISTORICAL PAPER RESEARCH DATA — NOT A TRADE SIGNAL",
                "candles": candles,
            }
            temporary = destination.with_suffix(destination.suffix + ".tmp")
            temporary.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            temporary.replace(destination)
            report.append({"underlying": symbol, "status": "OK",
                           "candles": len(candles), "file": str(destination)})
        except Exception as exc:
            report.append({"underlying": symbol, "status": "ERROR", "error": str(exc)})
    return {
        "requested": len(symbols),
        "succeeded": sum(x["status"] == "OK" for x in report),
        "skipped": sum(x["status"] == "SKIPPED_EXISTS" for x in report),
        "failed": sum(x["status"] in {"ERROR", "NO_FUTURE_CONTRACT", "NO_VALID_CANDLES"} for x in report),
        "results": report,
        "label": "PAPER / READ-ONLY — NO ORDERS PLACED",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Export Kotak FUTSTK historical candles (read-only)")
    parser.add_argument("--master", default="nse_fo_master.csv")
    parser.add_argument("--days", type=int, default=5)
    parser.add_argument("--interval", choices=sorted(KotakREST.HISTORICAL_INTERVALS), default="5min")
    parser.add_argument("--symbols", nargs="*", help="Optional stock symbols; default exports all stock F&O")
    parser.add_argument("--output", default="data/historical")
    parser.add_argument("--force", action="store_true", help="Replace existing symbol files")
    args = parser.parse_args()
    try:
        if not 1 <= args.days <= KotakREST.HISTORICAL_INTERVALS[args.interval]:
            raise ValueError(f"--days must be between 1 and {KotakREST.HISTORICAL_INTERVALS[args.interval]} for {args.interval}")
        broker = KotakREST.from_environment()
        broker.login()
        master_path = Path(args.master)
        if not master_path.exists():
            master_path = broker.download_nse_fo_master(args.master)
        rows = load_fno_rows(master_path)
        futures = choose_futures(rows)
        all_symbols = select_underlyings(rows, [], True)
        symbols = ([x.strip().upper() for x in args.symbols if x.strip()]
                   if args.symbols else all_symbols)
        if not symbols:
            raise ValueError("No stock F&O underlyings found in the NSE F&O master.")
        today = datetime.now(IST).date()
        start_date, end_date = date_range_for_days(today, args.days)
        print(f"Exporting {len(symbols)} stock(s), {args.interval}, {start_date} to {end_date}.")
        print("Kotak historical requests are paced; exporting all stocks can take time.")
        result = export_history(broker, futures, symbols, start_date, end_date,
                                args.interval, Path(args.output), args.force)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        print("PAPER / READ-ONLY MODE — NO ORDERS PLACED.")
        return 0 if result["failed"] == 0 else 1
    except Exception as exc:
        print("EXPORT ERROR:", str(exc), file=sys.stderr)
        print("PAPER / READ-ONLY MODE — NO ORDERS PLACED.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
