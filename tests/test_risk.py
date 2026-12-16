import unittest

from engine.risk import build_risk_plan, daily_loss_locked, position_size_by_risk


class RiskTests(unittest.TestCase):
    def test_allocation_is_80_percent_capped_at_ten_lakh(self):
        plan = build_risk_plan(2_000_000)
        self.assertEqual(plan.permitted_allocation, 1_000_000)
        self.assertEqual(plan.trade_risk_budget, 0)
        self.assertEqual(plan.daily_loss_lock, 100_000)

    def test_trade_risk_is_three_percent_of_actual_trade_deployment(self):
        plan = build_risk_plan(500_000, trade_deployment=50_000)
        self.assertEqual(plan.trade_risk_budget, 1_500)

    def test_small_account_allocation(self):
        plan = build_risk_plan(100_000)
        self.assertEqual(plan.permitted_allocation, 80_000)

    def test_position_size_respects_lot(self):
        self.assertEqual(position_size_by_risk(1000, 100, 95, 25), 200)

    def test_daily_lock(self):
        self.assertTrue(daily_loss_locked(10_000, 100_000))
        self.assertFalse(daily_loss_locked(9_999, 100_000))

    def test_rejects_risk_over_five_percent(self):
        with self.assertRaises(ValueError):
            build_risk_plan(100_000, trade_risk_pct=0.06)


if __name__ == "__main__":
    unittest.main()
