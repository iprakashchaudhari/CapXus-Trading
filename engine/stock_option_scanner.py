"""Read-only stock option-chain scanner; outputs research watchlists, not trade calls."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable

from engine.kotak_market_data import KotakNeoMarketData


@dataclass(frozen=True)
class OptionWatch:
    underlying: str
    side: str
    symbol: str
    expiry: str
    strike: float | None
    ltp: float | None
    volume: int
    oi: int
    oi_change: int
    moneyness: str
    label: str = "WATCH ONLY — verify chart and risk before any paper entry"


def _number(value, cast=float):
    try:
        if value is None or value == "":
            return None
        return cast(float(value))
    except (TypeError, ValueError, OverflowError):
        return None


def scan_option_chain(
    market_data: KotakNeoMarketData,
    underlying: str,
    exchange: str = "nse_fo",
    expiry: str | None = None,
    count: int = 40,
    min_volume: int = 1,
) -> list[OptionWatch]:
    chain = market_data.option_chain(underlying, exchange, expiry, count)
    common = chain.get("common_data") or {}
    actual_expiry = str(common.get("expiryDt") or expiry or "")
    results: list[OptionWatch] = []

    for side, rows in (("CE", chain.get("call", [])), ("PE", chain.get("put", []))):
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict):
                continue
            instrument = row.get("instrument") or {}
            quote = row.get("quote") or {}
            oi = row.get("openInterest") or {}
            volume = _number(quote.get("volume"), int) or 0
            if volume < min_volume:
                continue
            results.append(OptionWatch(
                underlying=underlying,
                side=side,
                symbol=str(instrument.get("symbol") or ""),
                expiry=actual_expiry,
                strike=_number(instrument.get("strikePrice")),
                ltp=_number(quote.get("ltp")),
                volume=volume,
                oi=_number(oi.get("current"), int) or 0,
                oi_change=_number(oi.get("change"), int) or 0,
                moneyness=str(instrument.get("moneyness") or "UNKNOWN"),
            ))

    # Liquidity-first ordering; this is not a directional recommendation.
    results.sort(key=lambda item: (item.volume, item.oi), reverse=True)
    return results


def scan_watchlist(
    market_data: KotakNeoMarketData,
    symbols: Iterable[str],
    exchange: str = "nse_fo",
    count: int = 40,
) -> list[dict]:
    report = []
    for symbol in symbols:
        try:
            rows = scan_option_chain(market_data, symbol, exchange, count=count)
            report.append({
                "underlying": symbol,
                "status": "OK",
                "contracts": [asdict(row) for row in rows],
            })
        except Exception as exc:  # isolate a bad symbol; keep other symbols scanning
            report.append({
                "underlying": symbol,
                "status": "ERROR",
                "error": str(exc),
                "contracts": [],
            })
    return report
