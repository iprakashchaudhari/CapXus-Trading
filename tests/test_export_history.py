import tempfile
import unittest
from pathlib import Path

from datetime import date

from scripts.export_history import choose_futures, date_range_for_days, export_history, parse_candles


class FakeBroker:
    def historical_candles(self, token, **kwargs):
        return [
            ["2026-12-15T09:15:00+05:30", "100", "105", "99", "103", "500"],
            ["2026-12-15T09:20:00+05:30", "103", "106", "102", "105", "600"],
        ]


class ExportHistoryTests(unittest.TestCase):
    def test_30_day_window_is_exactly_30_inclusive_dates(self):
        start, end = date_range_for_days(date(2026, 12, 16), 30)
        self.assertEqual(start, "2026-11-17")
        self.assertEqual(end, "2026-12-16")
        self.assertEqual((date.fromisoformat(end) - date.fromisoformat(start)).days + 1, 30)

    def test_one_day_window_uses_same_start_and_end(self):
        self.assertEqual(date_range_for_days(date(2026, 12, 16), 1),
                         ("2026-12-16", "2026-12-16"))

    def test_parse_candles_converts_numeric_values_and_skips_bad_rows(self):
        rows = parse_candles([["t", "1", "3", "0.5", "2", "10"], ["bad"]])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["close"], 2.0)
        self.assertEqual(rows[0]["volume"], 10.0)

    def test_parse_candles_rejects_invalid_ohlc(self):
        self.assertEqual(parse_candles([["t", 10, 5, 1, 8]]), [])

    def test_choose_nearest_expiry_future(self):
        rows = [
            {"kind": "FUTSTK", "underlying": "ABC", "expiry": "2027-01-29", "token": "2"},
            {"kind": "FUTSTK", "underlying": "ABC", "expiry": "2026-12-31", "token": "1"},
            {"kind": "OPTSTK", "underlying": "ABC", "expiry": "2026-12-31", "token": "3"},
        ]
        self.assertEqual(choose_futures(rows)["ABC"]["token"], "1")

    def test_export_writes_backtest_compatible_payload_and_skips_existing(self):
        futures = {"ABC": {"token": "123", "symbol": "ABC-FUT", "expiry": "2026-12-31"}}
        with tempfile.TemporaryDirectory() as temp:
            first = export_history(FakeBroker(), futures, ["ABC"], "2026-12-10",
                                   "2026-12-15", "5min", Path(temp))
            self.assertEqual(first["succeeded"], 1)
            saved = Path(temp) / "ABC_5min.json"
            import json
            payload = json.loads(saved.read_text())
            self.assertEqual(payload["candles"][0]["open"], 100.0)
            second = export_history(FakeBroker(), futures, ["ABC"], "2026-12-10",
                                    "2026-12-15", "5min", Path(temp))
            self.assertEqual(second["skipped"], 1)


if __name__ == "__main__":
    unittest.main()
