"""Read-only stock-option scanner plus historical-candle SMC/ICT research."""
from __future__ import annotations

import csv
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from engine.kotak_rest import KotakREST
from engine.smc_ict import Candle, analyze_structure, scan as scan_smc_ict
from engine.confirmation import OHLC, confirmation_report


IST = timezone(timedelta(hours=5, minutes=30))
KOTAK_EXPIRY_OFFSET = 315511200


def load_fno_rows(path: Path) -> list[dict]:
    rows: list[dict] = []
    now = datetime.now(IST)
    with path.open(encoding="utf-8-sig", errors="replace", newline="") as handle:
        for original in csv.DictReader(handle):
            row = {str(key).strip(): value for key, value in original.items() if key is not None}
            kind = str(row.get("pInstType", "")).strip().upper()
            if kind not in {"OPTSTK", "FUTSTK"}:
                continue
            try:
                name = str(row.get("pSymbolName", "")).strip().upper()
                option = str(row.get("pOptionType", "")).strip().upper()
                symbol = str(row.get("pTrdSymbol", "")).strip()
                token = str(row.get("pSymbol", "")).strip()
                segment = str(row.get("pExchSeg", "")).strip().lower()
                lot = int(float(row.get("lLotSize") or row.get("iLotSize") or 0))
                raw_expiry = int(float(row.get("pExpiryDate") or row.get("lExpiryDate") or 0))
                strike_raw = float(row.get("dStrikePrice;") or row.get("dStrikePrice") or 0)
                if not (name and symbol and token and segment == "nse_fo" and lot > 0 and raw_expiry > 0):
                    continue
                if kind == "OPTSTK" and option not in {"CE", "PE"}:
                    continue
                expiry_ts = raw_expiry + KOTAK_EXPIRY_OFFSET
                expiry = datetime.fromtimestamp(expiry_ts, timezone.utc).astimezone(IST)
                if expiry <= now:
                    continue
                rows.append({
                    "kind": kind, "underlying": name, "option": option,
                    "symbol": symbol, "token": token, "lot_size": lot,
                    "strike": strike_raw / 100, "expiry": expiry.isoformat(),
                })
            except (ValueError, TypeError, OverflowError):
                continue
    return rows


def select_underlyings(rows: list[dict], configured_symbols: list[str], scan_all_fno: bool) -> list[str]:
    """Return configured symbols or every underlying with matching stock futures and options."""
    if not scan_all_fno:
        return list(dict.fromkeys(str(value).strip().upper() for value in configured_symbols if str(value).strip()))

    futures = {row["underlying"] for row in rows if row.get("kind") == "FUTSTK"}
    options = {row["underlying"] for row in rows if row.get("kind") == "OPTSTK"}
    return sorted(futures & options)


def research_smc_ict(broker: KotakREST, future: dict, interval: str = "5min",
                     lookback_days: int = 10, max_fvg_zones: int = 10,
                     confirmation_lookback: int = 50) -> dict:
    """Analyze historical FUTSTK candles; output research labels only."""
    today = datetime.now(IST).date()
    start = today - timedelta(days=lookback_days)
    raw = broker.historical_candles(
        future["token"],
        from_date=start.isoformat(),
        to_date=today.isoformat(),
        interval=interval,
        exchange="nse_fo",
    )
    candles = []
    ohlc_candles = []
    for row in raw:
        if not isinstance(row, (list, tuple)) or len(row) < 5:
            continue
        try:
            # Kotak candle row: timestamp, open, high, low, close, volume, oi.
            ohlc = OHLC(open=float(row[1]), high=float(row[2]), low=float(row[3]), close=float(row[4]))
            ohlc_candles.append(ohlc)
            candles.append(Candle(high=ohlc.high, low=ohlc.low, close=ohlc.close))
        except (TypeError, ValueError, IndexError):
            continue

    result = scan_smc_ict(candles)
    if max_fvg_zones < 1 or max_fvg_zones > 50:
        raise ValueError("max_fvg_zones must be between 1 and 50.")
    latest_gaps = result.fair_value_gaps[-max_fvg_zones:]
    return {
        "status": "OK" if result.bias != "INSUFFICIENT_DATA" else "INSUFFICIENT_DATA",
        "instrument": future["symbol"],
        "interval": interval,
        "candles_received": len(candles),
        "bias": result.bias,
        "market_structure": analyze_structure(candles),
        "confirmation": confirmation_report(candles, lookback=confirmation_lookback, ohlc_candles=ohlc_candles),
        "fvg_zones_total": len(result.fair_value_gaps),
        "fvg_zones_returned": len(latest_gaps),
        "fair_value_gaps": [
            {
                "direction": gap.direction,
                "lower": gap.lower,
                "upper": gap.upper,
                "candle_index": gap.candle_index,
            }
            for gap in latest_gaps
        ],
        "label": "PAPER RESEARCH ONLY — NOT A TRADE SIGNAL",
        "note": result.note,
    }


def build_scan_summary(results: list[dict]) -> dict:
    """Build a compact, count-only overview without interpreting candidates as signals."""
    summary = {
        "symbols_total": len(results),
        "quote_ok": 0,
        "quote_errors": 0,
        "history_ok": 0,
        "history_unavailable": 0,
        "bullish_research_candidates": 0,
        "bearish_research_candidates": 0,
        "no_confirmation": 0,
        "liquidity_sweeps_detected": 0,
        "market_bias": {"BULLISH": 0, "BEARISH": 0, "RANGE": 0, "UNKNOWN": 0},
    }
    for item in results:
        if item.get("quote_status") == "ERROR":
            summary["quote_errors"] += 1
        elif item.get("status") == "OK":
            summary["quote_ok"] += 1
        research = item.get("smc_ict_research") or {}
        if research.get("status") == "OK":
            summary["history_ok"] += 1
        elif research.get("status") == "HISTORICAL_DATA_UNAVAILABLE":
            summary["history_unavailable"] += 1
        confirmation = research.get("confirmation") or {}
        candidate = confirmation.get("candidate", "NONE")
        if candidate == "BULLISH_RESEARCH_CANDIDATE":
            summary["bullish_research_candidates"] += 1
        elif candidate == "BEARISH_RESEARCH_CANDIDATE":
            summary["bearish_research_candidates"] += 1
        elif confirmation:
            summary["no_confirmation"] += 1
        structure = research.get("market_structure") or {}
        bias = structure.get("trend", "UNKNOWN")
        if bias not in summary["market_bias"]:
            bias = "UNKNOWN"
        summary["market_bias"][bias] += 1
        if structure.get("liquidity_sweep") not in (None, "", "NONE"):
            summary["liquidity_sweeps_detected"] += 1
    return summary


def main() -> int:
    config_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("config/watchlist.example.json")
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
        configured_symbols = [str(value).strip().upper() for value in config.get("symbols", [])]
        scan_all_fno = bool(config.get("scan_all_fno", True))

        interval = str(config.get("historical_interval", "5min"))
        lookback_days = int(config.get("historical_lookback_days", 10))
        if lookback_days < 1 or lookback_days > 30:
            raise ValueError("historical_lookback_days must be between 1 and 30.")
        max_fvg_zones = int(config.get("max_fvg_zones", 10))
        confirmation_lookback = int(config.get("confirmation_lookback", 50))
        if confirmation_lookback < 20 or confirmation_lookback > 500:
            raise ValueError("confirmation_lookback must be between 20 and 500.")
        if max_fvg_zones < 1 or max_fvg_zones > 50:
            raise ValueError("max_fvg_zones must be between 1 and 50.")

        broker = KotakREST.from_environment()
        broker.login()
        master_path = broker.download_nse_fo_master()
        rows = load_fno_rows(master_path)
        print("NSE F&O master loaded:", len(rows), "valid stock-option/future contracts")
        symbols = select_underlyings(rows, configured_symbols, scan_all_fno)
        if not symbols:
            raise ValueError("No underlyings have both stock futures and stock options.")
        print("Scanning", len(symbols), "unique NSE stock F&O underlyings",
              "(all F&O stocks)" if scan_all_fno else "(configured watchlist)")
        report = []

        for index, name in enumerate(symbols, start=1):
            print(f"[{index}/{len(symbols)}] Scanning {name}...", flush=True)
            futures = [row for row in rows if row["underlying"] == name and row["kind"] == "FUTSTK"]
            options = [row for row in rows if row["underlying"] == name and row["kind"] == "OPTSTK"]
            expiries = sorted(set(row["expiry"] for row in futures) & set(row["expiry"] for row in options))
            if not expiries:
                report.append({"underlying": name, "status": "NO_MATCHING_FUTURE_AND_OPTION_EXPIRY"})
                continue
            expiry = expiries[0]
            future = next(row for row in futures if row["expiry"] == expiry)
            item = {
                "underlying": name,
                "status": "OK",
                "reference_instrument": future["symbol"],
                "expiry": expiry,
            }
            try:
                future_quote = broker.quote(future["token"])
                reference_price = float(future_quote["ltp"])
                expiry_options = [row for row in options if row["expiry"] == expiry]
                strikes = sorted(set(row["strike"] for row in expiry_options))
                atm = min(strikes, key=lambda strike: abs(strike - reference_price))
                selected = {
                    side: next((row for row in expiry_options
                                if row["strike"] == atm and row["option"] == side), None)
                    for side in ("CE", "PE")
                }
                quotes = {}
                for side, contract in selected.items():
                    if contract is None:
                        quotes[side] = {"status": "CONTRACT_NOT_FOUND"}
                        continue
                    quote = broker.quote(contract["token"])
                    quotes[side] = {
                        "symbol": contract["symbol"], "strike": contract["strike"],
                        "expiry": contract["expiry"], "lot_size": contract["lot_size"],
                        "ltp": quote.get("ltp"), "display_symbol": quote.get("display_symbol"),
                        "label": "WATCH ONLY — NOT A TRADE SIGNAL",
                    }
                item.update({
                    "reference_future_ltp": reference_price,
                    "atm_strike": atm,
                    "options": quotes,
                })
            except Exception as exc:
                item["quote_status"] = "ERROR"
                item["quote_error"] = str(exc)

            try:
                item["smc_ict_research"] = research_smc_ict(
                    broker, future, interval=interval, lookback_days=lookback_days,
                    max_fvg_zones=max_fvg_zones, confirmation_lookback=confirmation_lookback
                )
            except Exception as exc:
                item["smc_ict_research"] = {
                    "status": "HISTORICAL_DATA_UNAVAILABLE",
                    "error": str(exc),
                    "label": "NO STRATEGY RESULT — DO NOT INFER A TRADE",
                }
            report.append(item)

        summary = build_scan_summary(report)
        output_path = Path("reports/latest_scan.json")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps({
            "created_at_ist": datetime.now(IST).isoformat(),
            "symbols_scanned": len(report),
            "summary": summary,
            "results": report,
            "label": "PAPER RESEARCH ONLY — NOT A TRADE SIGNAL",
        }, indent=2, ensure_ascii=False), encoding="utf-8")
        print("\\nSCAN SUMMARY")
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        print(json.dumps(report, indent=2, ensure_ascii=False))
        print(f"Scan report saved: {output_path}", flush=True)
        print("PAPER / READ-ONLY MODE — NO ORDERS PLACED.")
        return 0
    except Exception as exc:
        print("SCANNER ERROR:", str(exc), file=sys.stderr)
        print("PAPER / READ-ONLY MODE — NO ORDERS PLACED.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
