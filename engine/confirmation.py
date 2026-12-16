"""Conservative, deterministic SMC/ICT-style confirmation research.

This is a simplified rules engine for paper research, not discretionary ICT
and not a trading signal. It intentionally requires multiple independent
conditions before emitting a research candidate.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from engine.smc_ict import Candle, analyze_structure, detect_fair_value_gaps


@dataclass(frozen=True)
class OHLC:
    open: float
    high: float
    low: float
    close: float

    def __post_init__(self):
        if self.high < self.low or not self.low <= self.open <= self.high or not self.low <= self.close <= self.high:
            raise ValueError("Invalid OHLC candle range")


def premium_discount(candles: Iterable[Candle], lookback: int = 50) -> dict:
    bars = tuple(candles)[-lookback:]
    if len(bars) < 2:
        return {"status": "INSUFFICIENT_DATA", "range_high": None, "range_low": None,
                "equilibrium": None, "zone": "UNKNOWN"}
    high = max(x.high for x in bars)
    low = min(x.low for x in bars)
    eq = (high + low) / 2
    price = bars[-1].close
    zone = "DISCOUNT" if price < eq else "PREMIUM" if price > eq else "EQUILIBRIUM"
    return {"status": "OK", "range_high": high, "range_low": low,
            "equilibrium": eq, "latest_close": price, "zone": zone}


def detect_order_blocks(candles: Iterable[OHLC], lookback: int = 80) -> list[dict]:
    """Basic displacement-based OB candidates; not a validated institutional order-flow model."""
    bars = tuple(candles)[-lookback:]
    found = []
    for i in range(0, len(bars) - 1):
        prev, impulse = bars[i], bars[i + 1]
        span = max(impulse.high - impulse.low, 1e-12)
        body = abs(impulse.close - impulse.open)
        if body / span < 0.65:
            continue
        if prev.close < prev.open and impulse.close > impulse.open and impulse.close > prev.high:
            found.append({"direction": "BULLISH", "lower": prev.low, "upper": prev.high,
                          "source_index": i, "status": "UNMITIGATED_CANDIDATE"})
        elif prev.close > prev.open and impulse.close < impulse.open and impulse.close < prev.low:
            found.append({"direction": "BEARISH", "lower": prev.low, "upper": prev.high,
                          "source_index": i, "status": "UNMITIGATED_CANDIDATE"})
    return found[-10:]


def confirmation_report(candles: Iterable[Candle], lookback: int = 50, ohlc_candles: Iterable[OHLC] | None = None) -> dict:
    bars = tuple(candles)
    if len(bars) < 20:
        return {"status": "INSUFFICIENT_DATA", "candidate": "NONE",
                "reasons": ["At least 20 candles are required."],
                "label": "PAPER RESEARCH ONLY — NOT A TRADE SIGNAL"}
    structure = analyze_structure(bars)
    pd = premium_discount(bars, lookback)
    gaps = detect_fair_value_gaps(bars)
    recent_gaps = [g for g in gaps if g.candle_index >= max(0, len(bars) - 12)]
    bullish_fvg = any(g.direction == "BULLISH" for g in recent_gaps)
    bearish_fvg = any(g.direction == "BEARISH" for g in recent_gaps)
    reasons = []
    candidate = "NONE"
    if structure["trend"] == "BULLISH" and structure["event"] in ("BULLISH_BOS", "BULLISH_CHOCH") and pd["zone"] == "DISCOUNT" and bullish_fvg:
        candidate = "BULLISH_RESEARCH_CANDIDATE"
        reasons = ["Bullish structure event", "Price in discount half of recent range", "Recent bullish FVG"]
    elif structure["trend"] == "BEARISH" and structure["event"] in ("BEARISH_BOS", "BEARISH_CHOCH") and pd["zone"] == "PREMIUM" and bearish_fvg:
        candidate = "BEARISH_RESEARCH_CANDIDATE"
        reasons = ["Bearish structure event", "Price in premium half of recent range", "Recent bearish FVG"]
    else:
        reasons = ["Full multi-condition confirmation not present; remain watch-only."]
    return {
        "status": "OK", "candidate": candidate, "market_structure": structure,
        "premium_discount": pd,
        "recent_fvg_count": len(recent_gaps),
        "order_blocks": detect_order_blocks(ohlc_candles) if ohlc_candles is not None else [],
        "reasons": reasons,
        "label": "PAPER RESEARCH ONLY — NOT A TRADE SIGNAL",
    }
