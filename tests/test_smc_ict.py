import unittest

from engine.smc_ict import Candle, classify_structure, detect_fair_value_gaps, scan


class SMCICTTests(unittest.TestCase):
    def test_bullish_structure_break(self):
        bars = [
            Candle(10, 8, 9), Candle(11, 8, 10), Candle(12, 9, 11),
            Candle(13, 10, 12), Candle(15, 12, 14),
        ]
        self.assertEqual(classify_structure(bars, 3), "BULLISH_BREAK")
        self.assertEqual(scan(bars).call_put_candidate, "CALL_CANDIDATE")

    def test_bearish_structure_break(self):
        bars = [
            Candle(12, 10, 11), Candle(12, 9, 10), Candle(11, 8, 9),
            Candle(10, 7, 8), Candle(8, 5, 6),
        ]
        self.assertEqual(classify_structure(bars, 3), "BEARISH_BREAK")
        self.assertEqual(scan(bars).call_put_candidate, "PUT_CANDIDATE")

    def test_fvg_detection(self):
        bars = [Candle(10, 8, 9), Candle(12, 9, 11), Candle(14, 11, 13)]
        gaps = detect_fair_value_gaps(bars)
        self.assertEqual(len(gaps), 1)
        self.assertEqual(gaps[0].direction, "BULLISH")
        self.assertEqual((gaps[0].lower, gaps[0].upper), (10, 11))

    def test_insufficient_data_is_not_trade(self):
        self.assertEqual(scan([Candle(10, 8, 9)]).call_put_candidate, "NO_TRADE")


if __name__ == "__main__":
    unittest.main()
