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


def scan(candles: Iterable[Candle]) -> ScanResult:
    bars = tuple(candles)
    bias = classify_structure(bars)
    candidate = {
        "BULLISH_BREAK": "CALL_CANDIDATE",
        "BEARISH_BREAK": "PUT_CANDIDATE",
    }.get(bias, "NO_TRADE")
    return ScanResult(bias, candidate, detect_fair_value_gaps(bars))
