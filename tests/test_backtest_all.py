import json
import tempfile
import unittest
from pathlib import Path

from scripts.run_backtest_all import backtest_file, run_universe


class AllStockBacktestTests(unittest.TestCase):
    def test_backtest_file_reads_export_payload(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ABC_5min.json"
            candles = [{"timestamp": str(i), "open": 100, "high": 101,
                        "low": 99, "close": 100} for i in range(125)]
            path.write_text(json.dumps({"underlying": "ABC", "candles": candles}))
            result = backtest_file(path)
            self.assertEqual(result["symbol"], "ABC")
            self.assertEqual(result["candles"], 125)
            self.assertEqual(result["status"], "OK")

    def test_universe_report_counts_symbols_and_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ABC_5min.json"
            candles = [{"timestamp": str(i), "open": 100, "high": 101,
                        "low": 99, "close": 100} for i in range(125)]
            path.write_text(json.dumps({"underlying": "ABC", "candles": candles}))
            report = run_universe(Path(folder), "*_5min.json", 100, 2.0, 0.0, 30)
            self.assertEqual(report["files_found"], 1)
            self.assertEqual(report["symbols_backtested"], 1)
            self.assertEqual(report["errors"], [])
            self.assertIn("limitations", report)


if __name__ == "__main__":
    unittest.main()
