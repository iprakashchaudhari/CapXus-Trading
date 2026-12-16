import json
import tempfile
import unittest
from pathlib import Path

from scripts.run_research_suite import run_suite


class ResearchSuiteTests(unittest.TestCase):
    def test_blocks_backtest_when_data_is_invalid(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "BAD_5min.json"
            path.write_text(json.dumps({
                "candles_count": 1,
                "candles": [{"timestamp": "2026-01-01T09:15:00+05:30",
                             "open": 10, "high": 8, "low": 9, "close": 10}]
            }))
            report = run_suite(Path(folder), warmup=20, min_test_trades=1)
            self.assertEqual(report["status"], "BLOCKED")
            self.assertIsNone(report["backtest"])
            self.assertEqual(report["data_validation"]["invalid_files"], 1)

    def test_blocks_when_no_history_files_exist(self):
        with tempfile.TemporaryDirectory() as folder:
            report = run_suite(Path(folder))
            self.assertEqual(report["status"], "BLOCKED")
            self.assertIsNone(report["walk_forward"])

    def test_runs_both_research_stages_after_validation(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ABC_5min.json"
            candles = []
            for i in range(150):
                price = 100 + (i % 7) * 0.1
                candles.append({
                    "timestamp": f"2026-01-{1 + i // 24:02d}T09:{15 + i % 24:02d}:00+05:30",
                    "open": price, "high": price + 1, "low": price - 1, "close": price + 0.2,
                })
            path.write_text(json.dumps({"underlying": "ABC", "candles_count": len(candles),
                                        "candles": candles}))
            report = run_suite(Path(folder), warmup=20, min_test_trades=1)
            self.assertEqual(report["data_validation"]["invalid_files"], 0)
            self.assertIn(report["status"], {"COMPLETED", "COMPLETED_WITH_ERRORS"})
            self.assertIsNotNone(report["backtest"])
            self.assertIsNotNone(report["walk_forward"])


if __name__ == "__main__":
    unittest.main()
