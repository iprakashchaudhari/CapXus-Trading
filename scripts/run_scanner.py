"""Read-only stock-option scanner using Kotak Neo REST and the NSE F&O master.

For each configured stock, it uses the nearest stock-future LTP as an ATM reference,
then checks only the matching-expiry ATM CE and PE quotes. Output is WATCH ONLY.
"""
from __future__ import annotations

import csv
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from engine.kotak_rest import KotakREST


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


def main() -> int:
    config_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("config/watchlist.example.json")
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
        symbols = [str(value).strip().upper() for value in config.get("symbols", [])]
        if not symbols:
            raise ValueError("Watchlist has no symbols.")

        broker = KotakREST.from_environment()
        broker.login()
        master_path = broker.download_nse_fo_master()
        rows = load_fno_rows(master_path)
        print("NSE F&O master loaded:", len(rows), "valid stock-option/future contracts")
        report = []

        for name in symbols:
            futures = [row for row in rows if row["underlying"] == name and row["kind"] == "FUTSTK"]
            options = [row for row in rows if row["underlying"] == name and row["kind"] == "OPTSTK"]
            expiries = sorted(set(row["expiry"] for row in futures) & set(row["expiry"] for row in options))
            if not expiries:
                report.append({"underlying": name, "status": "NO_MATCHING_FUTURE_AND_OPTION_EXPIRY"})
                continue
            expiry = expiries[0]
            future = next(row for row in futures if row["expiry"] == expiry)
            try:
                future_quote = broker.quote(future["token"])
                spot_reference = float(future_quote["ltp"])
                expiry_options = [row for row in options if row["expiry"] == expiry]
                strikes = sorted(set(row["strike"] for row in expiry_options))
                atm = min(strikes, key=lambda strike: abs(strike - spot_reference))
                selected = {
                    side: next((row for row in expiry_options if row["strike"] == atm and row["option"] == side), None)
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
                report.append({
                    "underlying": name, "status": "OK", "reference_future_ltp": spot_reference,
                    "expiry": expiry, "atm_strike": atm, "options": quotes,
                })
            except Exception as exc:
                report.append({"underlying": name, "status": "QUOTE_ERROR", "error": str(exc)})

        print(json.dumps(report, indent=2, ensure_ascii=False))
        print("PAPER / READ-ONLY MODE — NO ORDERS PLACED.")
        return 0
    except Exception as exc:
        print("SCANNER ERROR:", str(exc), file=sys.stderr)
        print("PAPER / READ-ONLY MODE — NO ORDERS PLACED.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
