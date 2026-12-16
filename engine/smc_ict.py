"""Deterministic SMC/ICT building blocks for historical or paper analysis.

No broker connectivity, live recommendations, or order placement is implemented here.
Input candles must be supplied by a trusted market-data adapter.
"""
from dataclasses import dataclass
from typing import Iterable, Optional


@dataclass(frozen=True)
class Candle:
    high: float
    low: float
    close: float

    def __post_init__(self):
        if self.high < self.low:
            raise ValueError("Candle high cannot be below low")
        if not self.low <= self.close <= self.high:
            raise ValueError("Candle close must be within its high/low range")


@dataclass(frozen=True)
class FairValueGap:
    direction: str
    lower: float
    upper: float
    candle_index: int


@dataclass(frozen=True)
class ScanResult:
    bias: str
    call_put_candidate: str
    fair_value_gaps: tuple[FairValueGap, ...]
    note: str = "Research candidate only; not a trade instruction."


def detect_fair_value_gaps(candles: Iterable[Candle]) -> tuple[FairValueGap, ...]:
    """Three-candle imbalance: bullish if candle[i-1].high < candle[i+1].low;
    bearish if candle[i-1].low > candle[i+1].high.
    """
    bars = tuple(candles)
    gaps = []
    for i in range(1, len(bars) - 1):
        left, right = bars[i - 1], bars[i + 1]
        if left.high < right.low:
            gaps.append(FairValueGap("BULLISH", left.high, right.low, i))
        elif left.low > right.high:
            gaps.append(FairValueGap("BEARISH", right.high, left.low, i))
    return tuple(gaps)


def classify_structure(candles: Iterable[Candle], lookback: int = 3) -> str:
    """Basic close-vs-prior-range structure filter, not full discretionary SMC."""
    bars = tuple(candles)
    if lookback < 2:
        raise ValueError("lookback must be at least 2")
    if len(bars) <= lookback:
        return "INSUFFICIENT_DATA"
    prior_high = max(bar.high for bar in bars[-lookback-1:-1])
    prior_low = min(bar.low for bar in bars[-lookback-1:-1])
    latest = bars[-1]
    if latest.close > prior_high:
        return "BULLISH_BREAK"
    if latest.close < prior_low:
        return "BEARISH_BREAK"
    return "RANGE"


def analyze_structure(candles: Iterable[Candle], swing_strength: int = 2) -> dict:
    """Research-only swing structure, BOS/CHOCH and liquidity-sweep checks.

    Pivots are confirmed only after swing_strength candles on their right.
    The latest candle is tested against the latest confirmed swing levels.
    """
    bars = tuple(candles)
    if swing_strength < 1 or len(bars) < (2 * swing_strength + 5):
        return {
            "trend": "UNKNOWN",
            "event": "INSUFFICIENT_DATA",
            "last_swing_high": None,
            "last_swing_low": None,
            "liquidity_sweep": "NONE",
        }

    swing_highs = []
    swing_lows = []
    for i in range(swing_strength, len(bars) - swing_strength):
        window = bars[i - swing_strength:i + swing_strength + 1]
        if bars[i].high == max(bar.high for bar in window):
            swing_highs.append((i, bars[i].high))
        if bars[i].low == min(bar.low for bar in window):
            swing_lows.append((i, bars[i].low))

    prior_highs = swing_highs[-2:]
    prior_lows = swing_lows[-2:]
    last_high = swing_highs[-1][1] if swing_highs else None
    last_low = swing_lows[-1][1] if swing_lows else None

    trend = "UNKNOWN"
    if len(prior_highs) == 2 and len(prior_lows) == 2:
        higher_highs = prior_highs[-1][1] > prior_highs[-2][1]
        higher_lows = prior_lows[-1][1] > prior_lows[-2][1]
        lower_highs = prior_highs[-1][1] < prior_highs[-2][1]
        lower_lows = prior_lows[-1][1] < prior_lows[-2][1]
        if higher_highs and higher_lows:
            trend = "BULLISH"
        elif lower_highs and lower_lows:
            trend = "BEARISH"

    latest = bars[-1]
    event = "NO_BREAK"
    if last_high is not None and latest.close > last_high:
        event = "BULLISH_BOS" if trend in ("BULLISH", "UNKNOWN") else "BULLISH_CHOCH"
    elif last_low is not None and latest.close < last_low:
        event = "BEARISH_BOS" if trend in ("BEARISH", "UNKNOWN") else "BEARISH_CHOCH"

    sweeps = []
    if last_high is not None and latest.high > last_high and latest.close < last_high:
        sweeps.append("BUY_SIDE_LIQUIDITY_SWEEP")
    if last_low is not None and latest.low < last_low and latest.close > last_low:
        sweeps.append("SELL_SIDE_LIQUIDITY_SWEEP")

    return {
        "trend": trend,
        "event": event,
        "last_swing_high": last_high,
        "last_swing_low": last_low,
        "liquidity_sweep": "+".join(sweeps) if sweeps else "NONE",
        "swing_strength": swing_strength,
    }


def scan(candles: Iterable[Candle]) -> ScanResult:
    bars = tuple(candles)
    bias = classify_structure(bars)
    candidate = {
        "BULLISH_BREAK": "CALL_CANDIDATE",
        "BEARISH_BREAK": "PUT_CANDIDATE",
    }.get(bias, "NO_TRADE")
    return ScanResult(bias, candidate, detect_fair_value_gaps(bars))
