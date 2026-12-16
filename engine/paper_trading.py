"""Persistent, read-only option paper-trading ledger for GROW MORE.

Consumes reports/latest_scan.json. It never calls broker order endpoints.
A paper position is opened only from an explicit multi-condition research
candidate with a valid ATM option quote and configured paper capital.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

IST = timezone(timedelta(hours=5, minutes=30))
LABEL = "PAPER SIMULATION ONLY — NO BROKER ORDERS OR REAL MONEY"


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read {path}: {exc}") from exc


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    temp.replace(path)


def process_scan(scan: dict, *, capital: float, journal_path: Path,
                 stop_pct: float = 0.20, target_r: float = 2.0,
                 max_trade_allocation_pct: float = 0.10,
                 max_open_positions: int = 5) -> dict:
    if capital <= 0 or not 0 < stop_pct < 1 or target_r <= 0:
        raise ValueError("capital>0, stop_pct between 0 and 1, target_r>0 required")
    if not 0 < max_trade_allocation_pct <= 0.25 or max_open_positions < 1:
        raise ValueError("Invalid per-trade allocation or open-position limit")

    now = datetime.now(IST)
    day = now.date().isoformat()
    state = _read_json(journal_path, {"version": 1, "capital": capital,
        "trading_day": day, "realized_pnl": 0.0, "open_positions": [],
        "closed_positions": [], "events": []})
    if float(state.get("capital", capital)) != float(capital):
        raise ValueError("Capital differs from journal. Use the same --capital used at first run.")
    if state.get("trading_day") != day:
        state["trading_day"] = day
        state["realized_pnl"] = 0.0
        state["events"].append({"time": now.isoformat(), "event": "NEW_TRADING_DAY"})
    allocation = min(capital * 0.80, 1_000_000.0)
    daily_loss_limit = allocation * 0.10

    # Mark open paper positions only when the latest scan has a fresh option quote.
    quote_map = {}
    for item in scan.get("results", []):
        for side, quote in (item.get("options") or {}).items():
            if isinstance(quote, dict):
                try:
                    price = float(quote.get("ltp"))
                    if price > 0:
                        quote_map[(item.get("underlying"), side, quote.get("expiry"), quote.get("strike"))] = price
                except (TypeError, ValueError):
                    continue

    still_open = []
    for position in state["open_positions"]:
        key = (position["underlying"], position["side"], position["expiry"], position["strike"])
        mark = quote_map.get(key)
        if mark is None:
            position["mark_status"] = "NO_FRESH_QUOTE"
            still_open.append(position)
            continue
        position["last_price"] = mark
        position["unrealized_pnl"] = round((mark - position["entry_price"]) * position["quantity"], 2)
        exit_reason = "STOP_LOSS" if mark <= position["stop_price"] else (
            "TARGET" if mark >= position["target_price"] else None)
        if exit_reason:
            pnl = round((mark - position["entry_price"]) * position["quantity"], 2)
            position.update({"exit_price": mark, "exit_time": now.isoformat(),
                             "exit_reason": exit_reason, "realized_pnl": pnl,
                             "status": "CLOSED"})
            state["closed_positions"].append(position)
            state["realized_pnl"] = round(float(state["realized_pnl"]) + pnl, 2)
            state["events"].append({"time": now.isoformat(), "event": "CLOSE",
                                    "underlying": position["underlying"],
                                    "reason": exit_reason, "pnl": pnl})
        else:
            position["mark_status"] = "MARKED"
            still_open.append(position)
    state["open_positions"] = still_open

    daily_locked = float(state["realized_pnl"]) <= -daily_loss_limit
    opened = []
    # Do not re-enter a contract that was already closed during this paper session.
    existing = {(p["underlying"], p["side"], p["expiry"], p["strike"])
                for p in state["open_positions"]}
    existing.update((p["underlying"], p["side"], p["expiry"], p["strike"])
                    for p in state["closed_positions"]
                    if p.get("exit_time", "").startswith(day))
    if not daily_locked and len(state["open_positions"]) < max_open_positions:
        for item in scan.get("results", []):
            research = item.get("smc_ict_research") or {}
            confirmation = research.get("confirmation") or {}
            candidate = confirmation.get("candidate")
            side = {"BULLISH_RESEARCH_CANDIDATE": "CE",
                    "BEARISH_RESEARCH_CANDIDATE": "PE"}.get(candidate)
            if not side:
                continue
            quote = (item.get("options") or {}).get(side) or {}
            try:
                entry = float(quote.get("ltp"))
                lot_size = int(quote.get("lot_size"))
                strike = float(quote.get("strike"))
                expiry = str(quote.get("expiry"))
            except (TypeError, ValueError):
                continue
            if entry <= 0 or lot_size <= 0 or not expiry:
                continue
            key = (item.get("underlying"), side, expiry, strike)
            if key in existing:
                continue
            stop = round(entry * (1 - stop_pct), 4)
            target = round(entry + (entry - stop) * target_r, 4)
            per_unit_risk = entry - stop
            risk_budget = allocation * 0.03
            risk_quantity = int(risk_budget // per_unit_risk)
            lots_by_risk = risk_quantity // lot_size
            trade_cap = allocation * max_trade_allocation_pct
            lots_by_capital = int(trade_cap // (entry * lot_size))
            lots = min(lots_by_risk, lots_by_capital)
            quantity = lots * lot_size
            deployment = entry * quantity
            if quantity <= 0 or deployment > allocation:
                continue
            position = {
                "underlying": item.get("underlying"), "side": side,
                "option_symbol": quote.get("symbol"), "expiry": expiry,
                "strike": strike, "lot_size": lot_size, "quantity": quantity,
                "entry_price": entry, "last_price": entry,
                "stop_price": stop, "target_price": target,
                "deployment": round(deployment, 2),
                "risk_budget": round(per_unit_risk * quantity, 2),
                "unrealized_pnl": 0.0, "entry_time": now.isoformat(),
                "status": "OPEN", "mark_status": "ENTRY_QUOTE",
                "source": candidate, "label": LABEL,
            }
            state["open_positions"].append(position)
            opened.append(position)
            existing.add(key)
            state["events"].append({"time": now.isoformat(), "event": "OPEN",
                                    "underlying": position["underlying"],
                                    "side": side, "quantity": quantity,
                                    "entry": entry, "stop": stop, "target": target})
            if len(state["open_positions"]) >= max_open_positions:
                break

    state.update({"updated_at": now.isoformat(), "capital": capital,
                  "allocation_limit": allocation, "daily_loss_limit": daily_loss_limit,
                  "daily_loss_locked": daily_locked or float(state["realized_pnl"]) <= -daily_loss_limit,
                  "unrealized_pnl": round(sum(float(p.get("unrealized_pnl", 0))
                                                for p in state["open_positions"]), 2),
                  "label": LABEL, "last_scan_at": scan.get("created_at_ist")})
    _write_json(journal_path, state)
    return {"opened_this_run": len(opened), "open_positions": len(state["open_positions"]),
            "closed_positions": len(state["closed_positions"]),
            "realized_pnl_today": state["realized_pnl"],
            "unrealized_pnl": state["unrealized_pnl"],
            "daily_loss_locked": state["daily_loss_locked"],
            "journal": str(journal_path), "label": LABEL}


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Update GROW MORE paper positions from latest read-only scan")
    parser.add_argument("--capital", type=float, required=True, help="Paper account capital in INR")
    parser.add_argument("--scan", default="reports/latest_scan.json")
    parser.add_argument("--journal", default="reports/paper_trading_journal.json")
    parser.add_argument("--stop-pct", type=float, default=0.20,
                        help="Simulated option-premium stop fraction; default 20%%")
    parser.add_argument("--target-r", type=float, default=2.0)
    parser.add_argument("--max-open", type=int, default=5)
    args = parser.parse_args()
    scan = _read_json(Path(args.scan), None)
    if not isinstance(scan, dict):
        parser.error(f"Scan report not found or invalid: {args.scan}; run the read-only scanner first.")
    result = process_scan(scan, capital=args.capital, journal_path=Path(args.journal),
                          stop_pct=args.stop_pct, target_r=args.target_r,
                          max_open_positions=args.max_open)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    print(LABEL)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
