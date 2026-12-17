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


def _insufficient_report() -> dict:
    checks = {
        "market_trend": {"passed": False, "observed": "UNKNOWN", "required": "BULLISH or BEARISH"},
        "directional_bos_choch": {"passed": False, "observed": "INSUFFICIENT_DATA", "required": "directional BOS or CHOCH"},
        "premium_discount_location": {"passed": False, "observed": "UNKNOWN", "required": "DISCOUNT for bullish / PREMIUM for bearish"},
        "recent_same_direction_fvg": {"passed": False, "observed": 0, "required": "same-direction FVG in latest 12 candles"},
    }
    return {
        "status": "INSUFFICIENT_DATA", "candidate": "NONE",
        "confirmation_checks": checks,
        "reasons": ["Insufficient candles: at least 20 are required."],
        "label": "PAPER RESEARCH ONLY — NOT A TRADE SIGNAL",
    }


def confirmation_report(candles: Iterable[Candle], lookback: int = 50, ohlc_candles: Iterable[OHLC] | None = None) -> dict:
    bars = tuple(candles)
    if len(bars) < 20:
        return _insufficient_report()

    structure = analyze_structure(bars)
    pd = premium_discount(bars, lookback)
    gaps = detect_fair_value_gaps(bars)
    recent_gaps = [g for g in gaps if g.candle_index >= max(0, len(bars) - 12)]
    bullish_fvg = any(g.direction == "BULLISH" for g in recent_gaps)
    bearish_fvg = any(g.direction == "BEARISH" for g in recent_gaps)

    bullish_trend = structure["trend"] == "BULLISH"
    bearish_trend = structure["trend"] == "BEARISH"
    bullish_event = structure["event"] in ("BULLISH_BOS", "BULLISH_CHOCH")
    bearish_event = structure["event"] in ("BEARISH_BOS", "BEARISH_CHOCH")
    bullish_zone = pd["zone"] == "DISCOUNT"
    bearish_zone = pd["zone"] == "PREMIUM"

    bullish_checks = {
        "market_trend": bullish_trend,
        "directional_bos_choch": bullish_event,
        "premium_discount_location": bullish_zone,
        "recent_same_direction_fvg": bullish_fvg,
    }
    bearish_checks = {
        "market_trend": bearish_trend,
        "directional_bos_choch": bearish_event,
        "premium_discount_location": bearish_zone,
        "recent_same_direction_fvg": bearish_fvg,
    }

    candidate = "NONE"
    direction = "NONE"
    active_checks = bullish_checks if bullish_trend or bullish_event or bullish_fvg else bearish_checks
    if all(bullish_checks.values()):
        candidate = "BULLISH_RESEARCH_CANDIDATE"
        direction = "BULLISH"
        active_checks = bullish_checks
    elif all(bearish_checks.values()):
        candidate = "BEARISH_RESEARCH_CANDIDATE"
        direction = "BEARISH"
        active_checks = bearish_checks

    check_labels = {
        "market_trend": "Market trend",
        "directional_bos_choch": "Directional BOS/CHOCH",
        "premium_discount_location": "Premium/discount location",
        "recent_same_direction_fvg": "Recent same-direction FVG",
    }
    reasons = (
        [f"{label}: CONFIRMED" for key, label in check_labels.items()]
        if candidate != "NONE" else
        [f"{label}: {'PASS' if passed else 'NOT MET'}"
         for key, label in check_labels.items() for passed in [active_checks[key]]
         if not passed]
    )
    if candidate == "NONE":
        reasons.append("No entry: all required confirmations must pass together; remain watch-only.")

    confirmation_checks = {
        "direction_evaluated": direction if direction != "NONE" else (
            "BULLISH" if active_checks is bullish_checks else "BEARISH"),
        "market_trend": {"passed": active_checks["market_trend"], "observed": structure["trend"]},
        "directional_bos_choch": {
            "passed": active_checks["directional_bos_choch"],
            "observed": structure["event"],
        },
        "premium_discount_location": {
            "passed": active_checks["premium_discount_location"],
            "observed": pd["zone"],
            "required": "DISCOUNT" if active_checks is bullish_checks else "PREMIUM",
        },
        "recent_same_direction_fvg": {
            "passed": active_checks["recent_same_direction_fvg"],
            "observed": [g.direction for g in recent_gaps],
            "required": "BULLISH" if active_checks is bullish_checks else "BEARISH",
            "lookback_candles": 12,
        },
    }

    return {
        "status": "OK", "candidate": candidate, "market_structure": structure,
        "premium_discount": pd,
        "recent_fvg_count": len(recent_gaps),
        "confirmation_checks": confirmation_checks,
        "reasons": reasons,
        "order_blocks": detect_order_blocks(ohlc_candles) if ohlc_candles is not None else [],
        "label": "PAPER RESEARCH ONLY — NOT A TRADE SIGNAL",
    }
