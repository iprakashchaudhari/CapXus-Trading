"""Unit tests for deterministic SMC/ICT research helpers.

Run from the repository root with:
    python -m unittest discover -s tests -v
"""
import unittest

from engine.smc_ict import (
    Candle,
    analyze_structure,
    classify_structure,
    detect_fair_value_gaps,
    scan,
)


class CandleValidationTests(unittest.TestCase):
    def test_rejects_high_below_low(self):
        with self.assertRaises(ValueError):
            Candle(high=9, low=10, close=9)

    def test_rejects_close_outside_range(self):
        with self.assertRaises(ValueError):
            Candle(high=10, low=8, close=11)


class FairValueGapTests(unittest.TestCase):
    def test_detects_bullish_gap(self):
        candles = [
            Candle(high=10, low=8, close=9),
            Candle(high=11, low=9, close=10),
            Candle(high=13, low=12, close=12.5),
        ]
        gaps = detect_fair_value_gaps(candles)
        self.assertEqual(len(gaps), 1)
        self.assertEqual(gaps[0].direction, "BULLISH")
        self.assertEqual((gaps[0].lower, gaps[0].upper), (10, 12))

    def test_detects_bearish_gap(self):
        candles = [
            Candle(high=13, low=12, close=12.5),
            Candle(high=12, low=10, close=11),
            Candle(high=9, low=8, close=8.5),
        ]
        gaps = detect_fair_value_gaps(candles)
        self.assertEqual(len(gaps), 1)
        self.assertEqual(gaps[0].direction, "BEARISH")
        self.assertEqual((gaps[0].lower, gaps[0].upper), (9, 12))


class StructureTests(unittest.TestCase):
    def test_classifies_bullish_break(self):
        candles = [
            Candle(high=10, low=8, close=9),
            Candle(high=11, low=8, close=10),
            Candle(high=10, low=7, close=9),
            Candle(high=12, low=8, close=11),
            Candle(high=14, low=10, close=13),
        ]
        self.assertEqual(classify_structure(candles, lookback=3), "BULLISH_BREAK")

    def test_classifies_bearish_break(self):
        candles = [
            Candle(high=12, low=10, close=11),
            Candle(high=12, low=9, close=10),
            Candle(high=11, low=8, close=9),
            Candle(high=10, low=7, close=8),
            Candle(high=8, low=5, close=6),
        ]
        self.assertEqual(classify_structure(candles, lookback=3), "BEARISH_BREAK")

    def test_insufficient_structure_is_reported(self):
        candles = [Candle(high=10, low=8, close=9)] * 5
        result = analyze_structure(candles)
        self.assertEqual(result["event"], "INSUFFICIENT_DATA")

    def test_scan_labels_are_research_candidates_only(self):
        candles = [
            Candle(high=10, low=8, close=9),
            Candle(high=11, low=8, close=10),
            Candle(high=10, low=7, close=9),
            Candle(high=12, low=8, close=11),
            Candle(high=14, low=10, close=13),
        ]
        result = scan(candles)
        self.assertEqual(result.bias, "BULLISH_BREAK")
        self.assertEqual(result.call_put_candidate, "CALL_CANDIDATE")
        self.assertIn("not a trade instruction", result.note.lower())


if __name__ == "__main__":
    unittest.main()
