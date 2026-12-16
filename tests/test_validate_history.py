import json
import tempfile
import unittest
from pathlib import Path

from scripts.validate_history import validate_file, validate_directory


class ValidateHistoryTests(unittest.TestCase):
    def write_payload(self, folder, name, candles, count=None):
        path = Path(folder) / name
        path.write_text(json.dumps({"candles_count": len(candles) if count is None else count,
                                    "candles": candles}), encoding="utf-8")
        return path

    def test_valid_chronological_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.write_payload(folder, "ABC_5min.json", [
                {"timestamp": "100", "open": 10, "high": 12, "low": 9, "close": 11},
                {"timestamp": "200", "open": 11, "high": 13, "low": 10, "close": 12},
            ])
            self.assertEqual(validate_file(path)["status"], "OK")

    def test_detects_bad_ohlc_and_order(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.write_payload(folder, "ABC_5min.json", [
                {"timestamp": "200", "open": 10, "high": 8, "low": 9, "close": 11},
                {"timestamp": "100", "open": 10, "high": 12, "low": 9, "close": 11},
            ])
            result = validate_file(path)
            self.assertEqual(result["status"], "INVALID")
            self.assertTrue(any("invalid OHLC" in x for x in result["issues"]))
            self.assertTrue(any("not chronological" in x for x in result["issues"]))

    def test_detects_duplicate_timestamp_and_metadata_mismatch(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.write_payload(folder, "ABC_5min.json", [
                {"timestamp": "100", "open": 10, "high": 12, "low": 9, "close": 11},
                {"timestamp": "100", "open": 11, "high": 13, "low": 10, "close": 12},
            ], count=3)
            issues = validate_file(path)["issues"]
            self.assertTrue(any("duplicate timestamp" in x for x in issues))
            self.assertTrue(any("metadata" in x for x in issues))

    def test_directory_summary(self):
        with tempfile.TemporaryDirectory() as folder:
            self.write_payload(folder, "ABC_5min.json", [
                {"timestamp": "100", "open": 10, "high": 12, "low": 9, "close": 11}
            ])
            result = validate_directory(Path(folder))
            self.assertEqual(result["files_checked"], 1)
            self.assertEqual(result["valid_files"], 1)


if __name__ == "__main__":
    unittest.main()
