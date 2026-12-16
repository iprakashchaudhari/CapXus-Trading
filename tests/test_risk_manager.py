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

    def test_daily_loss_limit_is_ten_percent_of_allowed_trading_fund(self):
        # ₹5 lakh account -> ₹4 lakh allowed trading fund -> ₹40,000 daily lock.
        self.assertEqual(self.rm.daily_loss_limit(Decimal("500000")), Decimal("40000.0000"))

    def test_per_trade_maximum_loss_is_three_percent_of_trade_deployment(self):
        # ₹50,000 deployed -> maximum loss budget is ₹1,500 (3%).
        self.assertEqual(self.rm.per_trade_stop_budget(Decimal("50000")), Decimal("1500.00"))
        self.assertEqual(self.rm.per_trade_max_loss(Decimal("50000")), Decimal("1500.00"))

    def test_live_mode_is_blocked(self):
        result = self.rm.check_entry(
            mode=TradingMode.LIVE, available_capital=Decimal("100000"),
            proposed_deployment=Decimal("50000"), daily_loss_so_far=Decimal("0"),
            proposed_stop_loss_amount=Decimal("1500"),
        )
        self.assertFalse(result.allowed)
        self.assertIn("LIVE mode", result.reason)

    def test_daily_loss_limit_blocks_entry(self):
        result = self.rm.check_entry(
            mode=TradingMode.PAPER, available_capital=Decimal("100000"),
            proposed_deployment=Decimal("50000"), daily_loss_so_far=Decimal("8000"),
            proposed_stop_loss_amount=Decimal("1500"),
        )
        # ₹1 lakh account -> ₹80,000 trading fund -> ₹8,000 daily lock.
        self.assertFalse(result.allowed)
        self.assertIn("Daily loss", result.reason)

    def test_trade_stop_loss_over_three_percent_is_blocked(self):
        result = self.rm.check_entry(
            mode=TradingMode.PAPER, available_capital=Decimal("100000"),
            proposed_deployment=Decimal("50000"), daily_loss_so_far=Decimal("0"),
            proposed_stop_loss_amount=Decimal("1501"),
        )
        self.assertFalse(result.allowed)
        self.assertIn("3% per-trade maximum", result.reason)

    def test_valid_paper_trade_at_exactly_three_percent_is_allowed(self):
        result = self.rm.check_entry(
            mode=TradingMode.PAPER, available_capital=Decimal("100000"),
            proposed_deployment=Decimal("50000"), daily_loss_so_far=Decimal("0"),
            proposed_stop_loss_amount=Decimal("1500"),
        )
        self.assertTrue(result.allowed)


if __name__ == "__main__":
    unittest.main()
