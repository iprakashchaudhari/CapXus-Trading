import json
import tempfile
import unittest
from pathlib import Path

from engine.paper_trading import process_scan


def sample_scan(candidate="BULLISH_RESEARCH_CANDIDATE", price=100.0):
    return {
        "created_at_ist": "2026-12-17T09:20:00+05:30",
        "results": [{
            "underlying": "ABC",
            "options": {"CE": {"ltp": price, "lot_size": 10, "strike": 100,
                               "expiry": "2027-01-28", "symbol": "ABCJAN100CE"}},
            "smc_ict_research": {"confirmation": {"candidate": candidate}},
        }],
    }


class PaperTradingTests(unittest.TestCase):
    def test_candidate_opens_paper_option_position_only(self):
        with tempfile.TemporaryDirectory() as folder:
            journal = Path(folder) / "paper.json"
            result = process_scan(sample_scan(), capital=100000, journal_path=journal)
            state = json.loads(journal.read_text())
            self.assertEqual(result["opened_this_run"], 1)
            self.assertEqual(state["open_positions"][0]["side"], "CE")
            self.assertEqual(state["open_positions"][0]["quantity"] % 10, 0)
            self.assertEqual(state["open_positions"][0]["stop_price"], 80.0)
            self.assertEqual(state["open_positions"][0]["target_price"], 140.0)
            self.assertIn("NO BROKER ORDERS", state["label"])

    def test_same_contract_is_not_opened_twice(self):
        with tempfile.TemporaryDirectory() as folder:
            journal = Path(folder) / "paper.json"
            process_scan(sample_scan(), capital=100000, journal_path=journal)
            result = process_scan(sample_scan(), capital=100000, journal_path=journal)
            self.assertEqual(result["opened_this_run"], 0)
            self.assertEqual(result["open_positions"], 1)

    def test_stop_exit_updates_realized_pnl(self):
        with tempfile.TemporaryDirectory() as folder:
            journal = Path(folder) / "paper.json"
            process_scan(sample_scan(), capital=100000, journal_path=journal)
            result = process_scan(sample_scan(price=79.0), capital=100000, journal_path=journal)
            state = json.loads(journal.read_text())
            self.assertEqual(result["open_positions"], 0)
            self.assertEqual(state["closed_positions"][0]["exit_reason"], "STOP_LOSS")
            self.assertLess(state["realized_pnl"], 0)

    def test_requires_same_capital_for_existing_journal(self):
        with tempfile.TemporaryDirectory() as folder:
            journal = Path(folder) / "paper.json"
            process_scan(sample_scan(), capital=100000, journal_path=journal)
            with self.assertRaises(ValueError):
                process_scan(sample_scan(), capital=200000, journal_path=journal)

    def test_invalid_capital_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                process_scan(sample_scan(), capital=0, journal_path=Path(folder) / "x.json")


if __name__ == "__main__":
    unittest.main()
