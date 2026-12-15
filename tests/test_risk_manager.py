import unittest
from decimal import Decimal

from engine.risk_manager import RiskManager, TradingMode


class RiskManagerTests(unittest.TestCase):
    def setUp(self):
        self.rm = RiskManager()

    def test_deployment_is_80_percent_below_ten_lakh(self):
        self.assertEqual(self.rm.max_deployment(Decimal("100000")), Decimal("80000.00"))

    def test_deployment_is_capped_at_ten_lakh(self):
        self.assertEqual(self.rm.max_deployment(Decimal("2000000")), Decimal("1000000"))

    def test_live_mode_is_blocked(self):
        result = self.rm.check_entry(
            mode=TradingMode.LIVE,
            available_capital=Decimal("100000"),
            proposed_deployment=Decimal("50000"),
            daily_start_equity=Decimal("100000"),
            current_equity=Decimal("100000"),
            per_trade_loss_limit_defined=True,
            stop_loss_defined=True,
        )
        self.assertFalse(result.allowed)
        self.assertIn("LIVE mode", result.reason)

    def test_daily_loss_limit_blocks_entry(self):
        result = self.rm.check_entry(
            mode=TradingMode.PAPER,
            available_capital=Decimal("100000"),
            proposed_deployment=Decimal("50000"),
            daily_start_equity=Decimal("100000"),
            current_equity=Decimal("90000"),
            per_trade_loss_limit_defined=True,
            stop_loss_defined=True,
        )
        self.assertFalse(result.allowed)
        self.assertIn("Daily loss", result.reason)

    def test_undefined_trade_risk_blocks_entry(self):
        result = self.rm.check_entry(
            mode=TradingMode.PAPER,
            available_capital=Decimal("100000"),
            proposed_deployment=Decimal("50000"),
            daily_start_equity=Decimal("100000"),
            current_equity=Decimal("99000"),
        )
        self.assertFalse(result.allowed)
        self.assertIn("Per-trade loss", result.reason)


if __name__ == "__main__":
    unittest.main()
