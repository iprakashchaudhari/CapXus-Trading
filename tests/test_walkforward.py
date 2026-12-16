import json
import tempfile
import unittest
from pathlib import Path

from engine.backtest import run_confirmation_backtest
from engine.confirmation import OHLC
from scripts.run_walkforward import run_walk_forward_file, run_universe


class WalkForwardTests(unittest.TestCase):
    def test_backtest_start_index_uses_prior_candles_as_warmup(self):
        bars = [OHLC(100, 101, 99, 100) for _ in range(130)]
        result = run_confirmation_backtest(bars, warmup=100, start_index=120)
        self.assertEqual(result["summary"]["trades"], 0)

    def test_walk_forward_file_splits_chronologically(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ABC_5min.json"
            candles = [{"open": 100, "high": 101, "low": 99, "close": 100}
                       for _ in range(150)]
            path.write_text(json.dumps({"underlying": "ABC", "candles": candles}))
            result = run_walk_forward_file(path, warmup=50, split_ratio=0.7,
                                           rr=2.0, cost=0.0, max_holding_bars=10)
            self.assertEqual(result["symbol"], "ABC")
            self.assertEqual(result["split_index"], 105)
            self.assertEqual(result["test"]["trades"], 0)

    def test_universe_reports_minimum_trade_filter(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ABC_5min.json"
            candles = [{"open": 100, "high": 101, "low": 99, "close": 100}
                       for _ in range(150)]
            path.write_text(json.dumps({"underlying": "ABC", "candles": candles}))
            report = run_universe(Path(folder), "*_5min.json", 50, 0.7,
                                  2.0, 0.0, 10, 10)
            self.assertEqual(report["symbols_tested"], 1)
            self.assertEqual(report["symbols_meeting_minimum_test_trades"], 0)
            self.assertEqual(report["errors"], [])


if __name__ == "__main__":
    unittest.main()
