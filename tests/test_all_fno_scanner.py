import unittest

from scripts.run_scanner import select_underlyings


class AllFnoUniverseTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {"underlying": "RELIANCE", "kind": "FUTSTK"},
            {"underlying": "RELIANCE", "kind": "OPTSTK"},
            {"underlying": "INFY", "kind": "FUTSTK"},
            {"underlying": "INFY", "kind": "OPTSTK"},
            {"underlying": "SBIN", "kind": "FUTSTK"},
            {"underlying": "ONLYOPT", "kind": "OPTSTK"},
            {"underlying": "ONLYFUT", "kind": "FUTSTK"},
            {"underlying": "RELIANCE", "kind": "OPTSTK"},
        ]

    def test_all_fno_mode_selects_unique_underlyings_with_both_contract_types(self):
        self.assertEqual(
            select_underlyings(self.rows, ["SBIN"], True),
            ["INFY", "RELIANCE"],
        )

    def test_watchlist_mode_preserves_configured_order_and_deduplicates(self):
        self.assertEqual(
            select_underlyings(self.rows, ["SBIN", "RELIANCE", "SBIN"], False),
            ["SBIN", "RELIANCE"],
        )

    def test_all_fno_mode_does_not_fall_back_to_watchlist_only(self):
        self.assertNotEqual(
            select_underlyings(self.rows, ["SBIN"], True),
            ["SBIN"],
        )


if __name__ == "__main__":
    unittest.main()
