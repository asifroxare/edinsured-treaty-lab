import unittest

from commission_sensitivity import analyze_commission_sensitivity


class TestCommissionSensitivity(unittest.TestCase):
    def setUp(self):
        self.risks = [{"risk_id": "A", "sum_insured": 1_000_000, "premium": 100_000, "claim": 50_000}]

    def test_results_and_break_even(self):
        result = analyze_commission_sensitivity(self.risks, 0.40, [0.20, 0.30], reinsurer_expenses=2_000)
        low, high = result["rows"]
        self.assertEqual(low["cedant_result"], 38_000)
        self.assertEqual(low["reinsurer_result"], 10_000)
        self.assertEqual(low["reinsurer_margin_pct"], 25.0)
        self.assertEqual(low["break_even_commission_pct"], 45.0)
        self.assertEqual(high["cedant_result"], 42_000)
        self.assertEqual(high["reinsurer_result"], 6_000)

    def test_zero_qs_is_not_applicable(self):
        row = analyze_commission_sensitivity(self.risks, 0.0, [0.30])["rows"][0]
        self.assertIsNone(row["reinsurer_margin_pct"])
        self.assertIn("Not applicable", row["portfolio_indication"])

    def test_invalid_rate_rejected(self):
        with self.assertRaises(ValueError):
            analyze_commission_sensitivity(self.risks, 0.40, [1.01])

    def test_nan_and_infinite_rates_rejected(self):
        for bad in (float("nan"), float("inf"), -0.01):
            with self.assertRaises(ValueError):
                analyze_commission_sensitivity(self.risks, 0.40, [0.20, bad])
