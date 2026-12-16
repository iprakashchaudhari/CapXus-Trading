import unittest

from engine.confirmation import OHLC, detect_order_blocks, premium_discount
from engine.smc_ict import Candle


class ConfirmationTests(unittest.TestCase):
    def test_premium_discount(self):
        bars = [Candle(10, 8, 9), Candle(12, 9, 11), Candle(11, 8, 9)]
        result = premium_discount(bars)
        self.assertEqual(result["zone"], "DISCOUNT")
        self.assertEqual(result["equilibrium"], 10.0)

    def test_order_block_detects_bullish_candidate(self):
        bars = [
            OHLC(10, 10.5, 8.5, 9),
            OHLC(9.2, 12.5, 9.0, 12.2),
            OHLC(12.0, 12.6, 11.5, 12.3),
        ]
        found = detect_order_blocks(bars)
        self.assertEqual(found[0]["direction"], "BULLISH")

    def test_invalid_ohlc_rejected(self):
        with self.assertRaises(ValueError):
            OHLC(12, 10, 8, 9)


if __name__ == "__main__":
    unittest.main()
