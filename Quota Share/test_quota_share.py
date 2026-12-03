"""
EdInsured Treaty Lab
Quota Share Engine - validation tests

Run with either:
    python -m unittest test_quota_share
    pytest test_quota_share.py
"""

import unittest

from quota_share import calculate_quota_share


class TestQuotaShareEngine(unittest.TestCase):

    def test_01_standard_quota_share(self):
        result = calculate_quota_share(
            gross_premium=100000, gross_claims=60000, qs_pct=0.40, ceding_comm_pct=0.30
        )
        self.assertEqual(result["cedant_metrics"]["premium_retained"], 60000)
        self.assertEqual(result["reinsurer_metrics"]["premium_ceded"], 40000)
        self.assertEqual(result["cedant_metrics"]["claims_retained"], 36000)
        self.assertEqual(result["reinsurer_metrics"]["claims_ceded"], 24000)
        self.assertEqual(result["cedant_metrics"]["ceding_commission_received"], 12000)
        self.assertEqual(result["cedant_metrics"]["cedant_net_result"], 36000)
        self.assertEqual(result["reinsurer_metrics"]["reinsurer_net_result"], 4000)
        self.assertEqual(result["combined_economics"]["combined_result"], 40000)

    def test_02_qs_zero_percent(self):
        result = calculate_quota_share(
            gross_premium=100000, gross_claims=50000, qs_pct=0.0, ceding_comm_pct=0.25
        )
        self.assertEqual(result["reinsurer_metrics"]["premium_ceded"], 0)
        self.assertEqual(result["reinsurer_metrics"]["claims_ceded"], 0)
        self.assertEqual(result["cedant_metrics"]["premium_retained"], 100000)
        self.assertEqual(result["cedant_metrics"]["claims_retained"], 50000)
        self.assertEqual(result["cedant_metrics"]["cedant_net_result"], 50000)

    def test_03_qs_hundred_percent(self):
        result = calculate_quota_share(
            gross_premium=100000, gross_claims=50000, qs_pct=1.0, ceding_comm_pct=0.20
        )
        self.assertEqual(result["cedant_metrics"]["premium_retained"], 0)
        self.assertEqual(result["cedant_metrics"]["claims_retained"], 0)
        self.assertEqual(result["reinsurer_metrics"]["premium_ceded"], 100000)
        self.assertEqual(result["reinsurer_metrics"]["claims_ceded"], 50000)
        self.assertEqual(result["cedant_metrics"]["ceding_commission_received"], 20000)
        self.assertEqual(result["cedant_metrics"]["cedant_net_result"], 20000)
        self.assertEqual(result["reinsurer_metrics"]["reinsurer_net_result"], 30000)
        self.assertEqual(result["combined_economics"]["combined_result"], 50000)

    def test_04_loss_ratio_120_percent(self):
        result = calculate_quota_share(
            gross_premium=100000, gross_claims=120000, qs_pct=0.50, ceding_comm_pct=0.20
        )
        # Cedant: 50,000 retained premium + 10,000 commission - 60,000 retained claims = 0
        self.assertEqual(result["cedant_metrics"]["cedant_net_result"], 0)
        # Reinsurer: 50,000 ceded premium - 10,000 commission - 60,000 ceded claims = -20,000
        self.assertEqual(result["reinsurer_metrics"]["reinsurer_net_result"], -20000)
        self.assertEqual(result["combined_economics"]["combined_result"], -20000)

    def test_05_no_claims(self):
        result = calculate_quota_share(
            gross_premium=100000, gross_claims=0, qs_pct=0.40, ceding_comm_pct=0.30
        )
        self.assertEqual(result["gross_metrics"]["gross_loss_ratio_pct"], 0)
        self.assertEqual(result["cedant_metrics"]["claims_retained"], 0)
        self.assertEqual(result["reinsurer_metrics"]["claims_ceded"], 0)
        self.assertEqual(result["combined_economics"]["combined_result"], 100000)

    def test_06_zero_commission(self):
        result = calculate_quota_share(
            gross_premium=100000, gross_claims=60000, qs_pct=0.40, ceding_comm_pct=0.0
        )
        self.assertEqual(result["cedant_metrics"]["ceding_commission_received"], 0)
        self.assertEqual(result["cedant_metrics"]["cedant_net_result"], 24000)
        self.assertEqual(result["reinsurer_metrics"]["reinsurer_net_result"], 16000)

    def test_07_expenses(self):
        result = calculate_quota_share(
            gross_premium=100000, gross_claims=60000, qs_pct=0.40, ceding_comm_pct=0.30,
            cedant_expenses=5000, reinsurer_expenses=2000
        )
        self.assertEqual(result["gross_metrics"]["gross_underwriting_result"], 35000)
        self.assertEqual(result["cedant_metrics"]["cedant_net_result"], 31000)
        self.assertEqual(result["reinsurer_metrics"]["reinsurer_net_result"], 2000)
        self.assertEqual(result["combined_economics"]["combined_result"], 33000)

    def test_08_loss_ratios(self):
        result = calculate_quota_share(
            gross_premium=100000, gross_claims=60000, qs_pct=0.40, ceding_comm_pct=0.30
        )
        self.assertEqual(result["gross_metrics"]["gross_loss_ratio_pct"], 60)
        self.assertEqual(result["cedant_metrics"]["net_loss_ratio_pct"], 60)
        self.assertEqual(result["reinsurer_metrics"]["reinsurer_loss_ratio_pct"], 60)

    def test_09_invalid_qs_rejected(self):
        for bad in (1.20, -0.1):
            with self.assertRaises(ValueError):
                calculate_quota_share(100000, 50000, qs_pct=bad, ceding_comm_pct=0.20)

    def test_10_invalid_commission_rejected(self):
        for bad in (1.20, -0.1):
            with self.assertRaises(ValueError):
                calculate_quota_share(100000, 50000, qs_pct=0.40, ceding_comm_pct=bad)

    def test_11_negative_premium_rejected(self):
        with self.assertRaises(ValueError):
            calculate_quota_share(-100000, 50000, qs_pct=0.40, ceding_comm_pct=0.20)

    def test_12_negative_claims_rejected(self):
        with self.assertRaises(ValueError):
            calculate_quota_share(100000, -50000, qs_pct=0.40, ceding_comm_pct=0.20)

    # ----------------------------------------------------------
    # New in Tranche 1
    # ----------------------------------------------------------

    def test_13_nan_and_infinity_rejected(self):
        bad_numbers = (float("nan"), float("inf"), float("-inf"))
        for bad in bad_numbers:
            with self.assertRaises(ValueError):
                calculate_quota_share(bad, 50000, 0.40, 0.20)
            with self.assertRaises(ValueError):
                calculate_quota_share(100000, bad, 0.40, 0.20)
            with self.assertRaises(ValueError):
                calculate_quota_share(100000, 50000, bad, 0.20)
            with self.assertRaises(ValueError):
                calculate_quota_share(100000, 50000, 0.40, bad)
            with self.assertRaises(ValueError):
                calculate_quota_share(100000, 50000, 0.40, 0.20, cedant_expenses=bad)
            with self.assertRaises(ValueError):
                calculate_quota_share(100000, 50000, 0.40, 0.20, reinsurer_expenses=bad)

    def test_14_text_and_missing_values_rejected(self):
        for bad in ("100000", None, True):
            with self.assertRaises(ValueError):
                calculate_quota_share(bad, 50000, 0.40, 0.20)
            with self.assertRaises(ValueError):
                calculate_quota_share(100000, 50000, bad, 0.20)

    def test_15_odd_cents_parts_add_up_exactly(self):
        # 100.05 split 50/50 cannot be split evenly in cents.
        # The two shares must still add back to exactly 100.05.
        result = calculate_quota_share(100.05, 33.33, qs_pct=0.50, ceding_comm_pct=0.25)
        ceded = result["reinsurer_metrics"]["premium_ceded"]
        retained = result["cedant_metrics"]["premium_retained"]
        self.assertEqual(round(ceded + retained, 2), 100.05)

        claims_ceded = result["reinsurer_metrics"]["claims_ceded"]
        claims_retained = result["cedant_metrics"]["claims_retained"]
        self.assertEqual(round(claims_ceded + claims_retained, 2), 33.33)

    def test_16_combined_result_equals_gross_result_less_all_expenses(self):
        result = calculate_quota_share(
            12345.67, 4321.09, qs_pct=0.37, ceding_comm_pct=0.275,
            cedant_expenses=111.11, reinsurer_expenses=22.22
        )
        expected = round(12345.67 - 4321.09 - 111.11 - 22.22, 2)
        self.assertEqual(result["combined_economics"]["combined_result"], expected)

    def test_17_tiny_negative_results_never_show_as_negative_zero(self):
        from quota_share import clean
        self.assertEqual(str(clean(-0.001)), "0.0")
        self.assertEqual(clean(12.5), 12.5)


if __name__ == "__main__":
    unittest.main()
