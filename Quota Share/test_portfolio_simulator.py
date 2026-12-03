"""
EdInsured Treaty Lab
Portfolio Quota Share Simulator — M3 Tests
"""

import unittest

from portfolio_simulator import simulate_portfolio


class TestPortfolioSimulator(unittest.TestCase):

    def setUp(self):

        self.portfolio = [
            {
                "risk_id": "Risk 001",
                "sum_insured": 10_000_000,
                "premium": 50_000,
                "claim": 2_000_000
            },
            {
                "risk_id": "Risk 002",
                "sum_insured": 5_000_000,
                "premium": 75_000,
                "claim": 0
            },
            {
                "risk_id": "Risk 003",
                "sum_insured": 20_000_000,
                "premium": 100_000,
                "claim": 500_000
            }
        ]

    # --------------------------------------------------
    # 1. STANDARD PORTFOLIO
    # --------------------------------------------------

    def test_standard_portfolio(self):

        result = simulate_portfolio(
            self.portfolio,
            qs_pct=0.40,
            ceding_comm_pct=0.30
        )

        self.assertEqual(
            result["portfolio"]["number_of_risks"],
            3
        )

        self.assertEqual(
            result["portfolio"]["gross_premium"],
            225_000
        )

        self.assertEqual(
            result["portfolio"]["gross_claims"],
            2_500_000
        )

    def test_gross_loss_ratio_uses_earned_premium_only(self):
        portfolio = [{
            "risk_id": "Risk 001",
            "sum_insured": 1_000_000,
            "premium": 100_000,
            "gross_earned_premium": 80_000,
            "claim": 60_000
        }]

        result = simulate_portfolio(
            portfolio,
            qs_pct=0.40,
            ceding_comm_pct=0.30
        )

        self.assertEqual(result["portfolio"]["gross_earned_premium"], 80_000)
        self.assertEqual(result["gross_metrics"]["gross_loss_ratio_pct"], 75.00)
        self.assertEqual(result["reinsurer"]["premium_ceded"], 40_000)
        self.assertEqual(result["cedant"]["premium_retained"], 60_000)

    def test_missing_earned_premium_defaults_to_written_premium(self):
        result = simulate_portfolio(
            [{
                "risk_id": "Risk 001",
                "sum_insured": 1_000_000,
                "premium": 100_000,
                "claim": 60_000
            }],
            qs_pct=0.40,
            ceding_comm_pct=0.30
        )

        self.assertEqual(result["portfolio"]["gross_earned_premium"], 100_000)
        self.assertEqual(result["gross_metrics"]["gross_loss_ratio_pct"], 60.00)

    def test_zero_earned_premium_returns_zero_gross_loss_ratio(self):
        result = simulate_portfolio(
            [{
                "risk_id": "Risk 001",
                "sum_insured": 1_000_000,
                "premium": 100_000,
                "gross_earned_premium": 0,
                "claim": 60_000
            }],
            qs_pct=0.40,
            ceding_comm_pct=0.30
        )

        self.assertEqual(result["gross_metrics"]["gross_loss_ratio_pct"], 0.00)

    def test_treaty_limit_classifies_below_equal_and_above_boundary(self):
        portfolio = [
            {"risk_id": "Risk A", "sum_insured": 8_000_000, "premium": 80_000, "claim": 0},
            {"risk_id": "Risk B", "sum_insured": 10_000_000, "premium": 100_000, "claim": 0},
            {"risk_id": "Risk C", "sum_insured": 15_000_000, "premium": 150_000, "claim": 0}
        ]

        result = simulate_portfolio(
            portfolio,
            qs_pct=0.40,
            ceding_comm_pct=0.30,
            treaty_limit=10_000_000
        )

        self.assertEqual(result["treaty"]["treaty_limit"], 10_000_000)
        self.assertEqual(result["risks"][0]["capacity"]["status"], "Automatic Treaty Acceptance")
        self.assertEqual(result["risks"][0]["capacity"]["excess_amount"], 0)
        self.assertEqual(result["risks"][1]["capacity"]["status"], "Automatic Treaty Acceptance")
        self.assertEqual(result["risks"][1]["capacity"]["excess_amount"], 0)
        self.assertEqual(result["risks"][2]["capacity"]["status"], "Special Acceptance Required")
        self.assertEqual(result["risks"][2]["capacity"]["excess_amount"], 5_000_000)

    def test_treaty_limit_does_not_change_financial_results(self):
        without_limit = simulate_portfolio(
            self.portfolio,
            qs_pct=0.40,
            ceding_comm_pct=0.30,
            cedant_expenses=12_000,
            reinsurer_expenses=8_000
        )
        with_limit = simulate_portfolio(
            self.portfolio,
            qs_pct=0.40,
            ceding_comm_pct=0.30,
            cedant_expenses=12_000,
            reinsurer_expenses=8_000,
            treaty_limit=10_000_000
        )

        self.assertEqual(with_limit["portfolio"], without_limit["portfolio"])
        self.assertEqual(with_limit["gross_metrics"], without_limit["gross_metrics"])
        self.assertEqual(with_limit["cedant"], without_limit["cedant"])
        self.assertEqual(with_limit["reinsurer"], without_limit["reinsurer"])
        self.assertEqual(with_limit["combined"], without_limit["combined"])
        self.assertEqual(with_limit["reconciliation"], without_limit["reconciliation"])

    def test_negative_treaty_limit_rejected(self):
        with self.assertRaises(ValueError):
            simulate_portfolio(
                self.portfolio,
                qs_pct=0.40,
                ceding_comm_pct=0.30,
                treaty_limit=-1
            )

    # --------------------------------------------------
    # 2. SINGLE RISK PORTFOLIO
    # --------------------------------------------------

    def test_single_risk_portfolio(self):

        portfolio = [self.portfolio[0]]

        result = simulate_portfolio(
            portfolio,
            qs_pct=0.40,
            ceding_comm_pct=0.30
        )

        self.assertEqual(
            result["portfolio"]["number_of_risks"],
            1
        )

        self.assertEqual(
            result["portfolio"]["gross_premium"],
            50_000
        )

        self.assertEqual(
            result["portfolio"]["gross_claims"],
            2_000_000
        )

    # --------------------------------------------------
    # 3. QS = 0%
    # --------------------------------------------------

    def test_zero_quota_share(self):

        result = simulate_portfolio(
            self.portfolio,
            qs_pct=0.0,
            ceding_comm_pct=0.30
        )

        self.assertEqual(
            result["reinsurer"]["premium_ceded"],
            0
        )

        self.assertEqual(
            result["reinsurer"]["claims_ceded"],
            0
        )

        self.assertEqual(
            result["cedant"]["premium_retained"],
            225_000
        )

        self.assertEqual(
            result["cedant"]["claims_retained"],
            2_500_000
        )

    # --------------------------------------------------
    # 4. QS = 100%
    # --------------------------------------------------

    def test_full_quota_share(self):

        result = simulate_portfolio(
            self.portfolio,
            qs_pct=1.0,
            ceding_comm_pct=0.30
        )

        self.assertEqual(
            result["cedant"]["premium_retained"],
            0
        )

        self.assertEqual(
            result["cedant"]["claims_retained"],
            0
        )

        self.assertEqual(
            result["reinsurer"]["premium_ceded"],
            225_000
        )

        self.assertEqual(
            result["reinsurer"]["claims_ceded"],
            2_500_000
        )

    # --------------------------------------------------
    # 5. NO CLAIMS
    # --------------------------------------------------

    def test_no_claims(self):

        portfolio = [
            {
                "risk_id": "Risk 001",
                "sum_insured": 10_000_000,
                "premium": 50_000,
                "claim": 0
            },
            {
                "risk_id": "Risk 002",
                "sum_insured": 5_000_000,
                "premium": 75_000,
                "claim": 0
            }
        ]

        result = simulate_portfolio(
            portfolio,
            qs_pct=0.40,
            ceding_comm_pct=0.30
        )

        self.assertEqual(
            result["portfolio"]["gross_claims"],
            0
        )

        self.assertEqual(
            result["cedant"]["claims_retained"],
            0
        )

        self.assertEqual(
            result["reinsurer"]["claims_ceded"],
            0
        )

    # --------------------------------------------------
    # 6. EMPTY PORTFOLIO
    # --------------------------------------------------

    def test_empty_portfolio_rejected(self):

        with self.assertRaises(ValueError):

            simulate_portfolio(
                [],
                qs_pct=0.40,
                ceding_comm_pct=0.30
            )

    # --------------------------------------------------
    # 7. NEGATIVE EXPENSES
    # --------------------------------------------------

    def test_negative_cedant_expenses_rejected(self):

        with self.assertRaises(ValueError):

            simulate_portfolio(
                self.portfolio,
                qs_pct=0.40,
                ceding_comm_pct=0.30,
                cedant_expenses=-1
            )

    # --------------------------------------------------
    # 8. PREMIUM RECONCILIATION
    # --------------------------------------------------

    def test_premium_reconciliation(self):

        result = simulate_portfolio(
            self.portfolio,
            qs_pct=0.40,
            ceding_comm_pct=0.30
        )

        self.assertEqual(
            result["reconciliation"]["premium_difference"],
            0
        )

    # --------------------------------------------------
    # 9. CLAIM RECONCILIATION
    # --------------------------------------------------

    def test_claim_reconciliation(self):

        result = simulate_portfolio(
            self.portfolio,
            qs_pct=0.40,
            ceding_comm_pct=0.30
        )

        self.assertEqual(
            result["reconciliation"]["claims_difference"],
            0
        )

    # --------------------------------------------------
    # 10. RESULT RECONCILIATION
    # --------------------------------------------------

    def test_result_reconciliation(self):

        result = simulate_portfolio(
            self.portfolio,
            qs_pct=0.40,
            ceding_comm_pct=0.30
        )

        self.assertEqual(
            result["reconciliation"]["result_difference"],
            0
        )

    # --------------------------------------------------
    # 11. LARGE PORTFOLIO
    # --------------------------------------------------

    def test_large_portfolio(self):

        portfolio = []

        for i in range(1000):

            portfolio.append({
                "risk_id": f"Risk {i + 1:04d}",
                "sum_insured": 10_000_000,
                "premium": 50_000,
                "claim": 100_000
            })

        result = simulate_portfolio(
            portfolio,
            qs_pct=0.40,
            ceding_comm_pct=0.30
        )

        self.assertEqual(
            result["portfolio"]["number_of_risks"],
            1000
        )

        self.assertEqual(
            result["portfolio"]["gross_premium"],
            50_000_000
        )

        self.assertEqual(
            result["portfolio"]["gross_claims"],
            100_000_000
        )

        self.assertEqual(
            result["reconciliation"]["premium_difference"],
            0
        )

        self.assertEqual(
            result["reconciliation"]["claims_difference"],
            0
        )

    # --------------------------------------------------
    # 12. RISK RESULTS PRESERVED
    # --------------------------------------------------

    def test_risk_results_preserved(self):

        result = simulate_portfolio(
            self.portfolio,
            qs_pct=0.40,
            ceding_comm_pct=0.30
        )

        self.assertEqual(
            len(result["risks"]),
            3
        )

        self.assertEqual(
            result["risks"][0]["risk"]["risk_id"],
            "Risk 001"
        )

        self.assertEqual(
            result["risks"][1]["risk"]["risk_id"],
            "Risk 002"
        )

        self.assertEqual(
            result["risks"][2]["risk"]["risk_id"],
            "Risk 003"
        )

    # --------------------------------------------------
    # 13. NEW IN TRANCHE 1: ROUNDING, ODD CENTS, BAD NUMBERS
    # --------------------------------------------------

    def test_odd_cents_reconcile_to_zero(self):
        # Before the fix these produced a difference of a few cents.
        portfolio = [
            {
                "risk_id": f"R{i}",
                "sum_insured": 1000,
                "premium": 100.05 + i * 0.01,
                "claim": 33.33 + i * 0.07
            }
            for i in range(200)
        ]

        result = simulate_portfolio(portfolio, qs_pct=0.35, ceding_comm_pct=0.275)

        self.assertEqual(result["reconciliation"]["premium_difference"], 0)
        self.assertEqual(result["reconciliation"]["claims_difference"], 0)
        self.assertEqual(result["reconciliation"]["result_difference"], 0)

    def test_random_portfolios_always_reconcile_to_zero(self):
        # A "fuzz" test: many random portfolios with random cents,
        # percentages and expenses. Every one must reconcile exactly.
        import random

        generator = random.Random(2026)  # fixed seed so the test is repeatable

        for _ in range(300):
            portfolio = []
            for i in range(generator.randint(1, 40)):
                portfolio.append({
                    "risk_id": f"R{i}",
                    "sum_insured": generator.randint(1, 50_000_000),
                    "premium": generator.randint(0, 9_000_000) / 100,
                    "claim": generator.randint(0, 9_000_000) / 100
                })

            result = simulate_portfolio(
                portfolio,
                qs_pct=generator.randint(0, 10000) / 10000,
                ceding_comm_pct=generator.randint(0, 10000) / 10000,
                cedant_expenses=generator.randint(0, 500_000) / 100,
                reinsurer_expenses=generator.randint(0, 500_000) / 100
            )

            self.assertEqual(result["reconciliation"]["premium_difference"], 0)
            self.assertEqual(result["reconciliation"]["claims_difference"], 0)
            self.assertEqual(result["reconciliation"]["result_difference"], 0)

    def test_nan_infinity_and_text_are_rejected(self):
        good = {"risk_id": "A", "sum_insured": 1_000_000, "premium": 100_000, "claim": 10_000}

        for field in ("sum_insured", "premium", "claim"):
            for bad in (float("nan"), float("inf"), "abc", None):
                risk = dict(good)
                risk[field] = bad
                with self.assertRaises(ValueError):
                    simulate_portfolio([risk], qs_pct=0.40, ceding_comm_pct=0.30)

        for bad in (float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                simulate_portfolio([good], 0.40, 0.30, cedant_expenses=bad)
            with self.assertRaises(ValueError):
                simulate_portfolio([good], 0.40, 0.30, reinsurer_expenses=bad)
            with self.assertRaises(ValueError):
                simulate_portfolio([good], 0.40, 0.30, treaty_limit=bad)

    def test_negative_earned_premium_rejected(self):
        with self.assertRaises(ValueError):
            simulate_portfolio(
                [{"risk_id": "A", "sum_insured": 1, "premium": 100,
                  "gross_earned_premium": -5, "claim": 0}],
                qs_pct=0.40, ceding_comm_pct=0.30
            )

    def test_zero_quota_share_and_zero_commission_are_respected(self):
        result = simulate_portfolio(self.portfolio, qs_pct=0.0, ceding_comm_pct=0.0)
        self.assertEqual(result["treaty"]["quota_share_pct"], 0.0)
        self.assertEqual(result["treaty"]["ceding_commission_pct"], 0.0)
        self.assertEqual(result["reinsurer"]["premium_ceded"], 0)


if __name__ == "__main__":
    unittest.main()
