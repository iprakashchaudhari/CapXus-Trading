import unittest

from scripts.run_scanner import build_scan_summary


class ScanSummaryTests(unittest.TestCase):
    def test_counts_quote_and_history_statuses(self):
        summary = build_scan_summary([
            {"underlying": "AAA", "status": "OK", "smc_ict_research": {"status": "OK"}},
            {"underlying": "BBB", "status": "OK", "quote_status": "ERROR",
             "smc_ict_research": {"status": "HISTORICAL_DATA_UNAVAILABLE"}},
        ])
        self.assertEqual(summary["symbols_total"], 2)
        self.assertEqual(summary["quote_ok"], 1)
        self.assertEqual(summary["quote_errors"], 1)
        self.assertEqual(summary["history_ok"], 1)
        self.assertEqual(summary["history_unavailable"], 1)

    def test_counts_research_candidates_and_structure(self):
        summary = build_scan_summary([
            {"smc_ict_research": {
                "status": "OK",
                "confirmation": {"candidate": "BULLISH_RESEARCH_CANDIDATE"},
                "market_structure": {"trend": "BULLISH", "liquidity_sweep": "SELL_SIDE_LIQUIDITY_SWEEP"},
            }},
            {"smc_ict_research": {
                "status": "OK",
                "confirmation": {"candidate": "BEARISH_RESEARCH_CANDIDATE"},
                "market_structure": {"trend": "BEARISH", "liquidity_sweep": "NONE"},
            }},
            {"smc_ict_research": {
                "status": "OK",
                "confirmation": {"candidate": "NONE"},
                "market_structure": {"trend": "RANGE", "liquidity_sweep": "NONE"},
            }},
        ])
        self.assertEqual(summary["bullish_research_candidates"], 1)
        self.assertEqual(summary["bearish_research_candidates"], 1)
        self.assertEqual(summary["no_confirmation"], 1)
        self.assertEqual(summary["liquidity_sweeps_detected"], 1)
        self.assertEqual(summary["market_bias"]["BULLISH"], 1)
        self.assertEqual(summary["market_bias"]["BEARISH"], 1)
        self.assertEqual(summary["market_bias"]["RANGE"], 1)

    def test_empty_results(self):
        summary = build_scan_summary([])
        self.assertEqual(summary["symbols_total"], 0)
        self.assertEqual(summary["market_bias"]["UNKNOWN"], 0)


if __name__ == "__main__":
    unittest.main()
