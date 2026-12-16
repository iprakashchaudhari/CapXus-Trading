import unittest

from engine.backtest import run_confirmation_backtest, summarize_trades
from engine.confirmation import OHLC


class BacktestTests(unittest.TestCase):
    def test_summary_metrics(self):
        result = summarize_trades([{"pnl": 10}, {"pnl": -5}, {"pnl": 5}])
        self.assertEqual(result["trades"], 3)
        self.assertEqual(result["net_pnl"], 10)
        self.assertEqual(result["win_rate_pct"], 66.67)

    def test_backtest_rejects_insufficient_data(self):
        bars = [OHLC(10, 11, 9, 10) for _ in range(20)]
        with self.assertRaises(ValueError):
            run_confirmation_backtest(bars, warmup=20)

    def test_backtest_returns_paper_label_and_summary(self):
        bars = [OHLC(100, 101, 99, 100) for _ in range(125)]
        result = run_confirmation_backtest(bars, warmup=100)
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["summary"]["trades"], 0)
        self.assertIn("PAPER BACKTEST", result["label"])


if __name__ == "__main__":
    unittest.main()
