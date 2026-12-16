import unittest

from engine.kotak_market_data import KotakNeoMarketData, MarketDataError
from engine.stock_option_scanner import scan_option_chain


class FakeNeoClient:
    def expiries(self, **kwargs):
        return {"expiries": ["2026-12-24", "2026-12-31"]}

    def option_chain(self, **kwargs):
        return {
            "data": {
                "common_data": {"expiryDt": "2026-12-24"},
                "call": [{
                    "instrument": {
                        "symbol": "ABC26DEC100CE",
                        "strikePrice": "100",
                        "moneyness": "ATM",
                    },
                    "quote": {"ltp": "12.5", "volume": 1200},
                    "openInterest": {"current": 5000, "change": 300},
                }],
                "put": [{
                    "instrument": {
                        "symbol": "ABC26DEC100PE",
                        "strikePrice": "100",
                        "moneyness": "ATM",
                    },
                    "quote": {"ltp": "11.5", "volume": 900},
                    "openInterest": {"current": 4500, "change": -100},
                }],
            }
        }


class BadClient(FakeNeoClient):
    def option_chain(self, **kwargs):
        return {"stat": "Not_Ok", "emsg": "Invalid instrument/code"}


class KotakMarketDataTests(unittest.TestCase):
    def setUp(self):
        self.market = KotakNeoMarketData(FakeNeoClient())

    def test_expiries(self):
        self.assertEqual(self.market.expiries("RELIANCE"), ["2026-12-24", "2026-12-31"])

    def test_option_chain_scan_returns_call_and_put_watch_rows(self):
        rows = scan_option_chain(self.market, "RELIANCE")
        self.assertEqual([row.side for row in rows], ["CE", "PE"])
        self.assertEqual(rows[0].volume, 1200)
        self.assertIn("WATCH ONLY", rows[0].label)

    def test_invalid_count_rejected(self):
        with self.assertRaises(ValueError):
            self.market.option_chain("RELIANCE", count=15)

    def test_api_error_is_reported(self):
        with self.assertRaises(MarketDataError):
            KotakNeoMarketData(BadClient()).option_chain("RELIANCE")


if __name__ == "__main__":
    unittest.main()
