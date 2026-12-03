"""
API tests for EdInsured Treaty Lab (M4.3)
Verifies POST /simulate integration with the underlying engine.
"""

import unittest
from fastapi.testclient import TestClient
from api import app

client = TestClient(app)


class TestSimulationAPI(unittest.TestCase):

    def setUp(self):
        self.sample_payload = {
            "risks": [
                {"risk_id": "Risk 001", "sum_insured": 10000000, "premium": 50000, "claim": 2000000},
                {"risk_id": "Risk 002", "sum_insured": 15000000, "premium": 75000, "claim": 500000},
                {"risk_id": "Risk 003", "sum_insured": 10000000, "premium": 100000, "claim": 0}
            ],
            "qs_pct": 0.40,
            "ceding_comm_pct": 0.30,
            "cedant_expenses": 0.0,
            "reinsurer_expenses": 0.0
        }

    def test_health(self):
        res = client.get("/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "ok")

    def test_post_simulate_success(self):
        res = client.post("/simulate", json=self.sample_payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()

        # Check Portfolio
        self.assertEqual(data["portfolio"]["number_of_risks"], 3)
        self.assertEqual(data["portfolio"]["gross_premium"], 225000)
        self.assertEqual(data["portfolio"]["gross_claims"], 2500000)

        # Check Reconciliations
        self.assertEqual(data["reconciliation"]["premium_difference"], 0.0)
        self.assertEqual(data["reconciliation"]["claims_difference"], 0.0)
        self.assertEqual(data["reconciliation"]["result_difference"], 0.0)

        # Check Risk Results
        self.assertEqual(len(data["risks"]), 3)

    def test_gross_earned_premium_changes_only_gross_loss_ratio_basis(self):
        payload = {
            "risks": [{
                "risk_id": "Risk 001",
                "sum_insured": 1_000_000,
                "gross_premium": 100_000,
                "gross_earned_premium": 80_000,
                "gross_claim": 60_000
            }],
            "qs_pct": 0.40,
            "ceding_comm_pct": 0.30
        }

        res = client.post("/simulate", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()

        self.assertEqual(data["portfolio"]["gross_premium"], 100_000)
        self.assertEqual(data["portfolio"]["gross_earned_premium"], 80_000)
        self.assertEqual(data["gross_metrics"]["gross_loss_ratio_pct"], 75.00)
        self.assertEqual(data["reinsurer"]["premium_ceded"], 40_000)

    def test_treaty_limit_capacity_classification(self):
        payload = self.sample_payload.copy()
        payload["treaty_limit"] = 10_000_000

        res = client.post("/simulate", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()

        self.assertEqual(data["risks"][0]["capacity"]["status"], "Automatic Treaty Acceptance")
        self.assertEqual(data["risks"][1]["capacity"]["status"], "Special Acceptance Required")
        self.assertEqual(data["risks"][1]["capacity"]["excess_amount"], 5_000_000)

    def test_commission_sensitivity_endpoint(self):
        payload = {"risks": self.sample_payload["risks"], "qs_pct": 0.40,
                   "commission_rates": [0.20, 0.30]}
        res = client.post("/commission-sensitivity", json=payload)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()["rows"]), 2)

    def test_capital_decision_endpoint(self):
        payload={"current_capital":80,"required_capital":100,"target_ratio_pct":100,
          "qs":{"gross_relief":30,"recognition_pct":.8,"counterparty_haircut_pct":.25,"annual_cost":5,"implementation_months":2},
          "equity":{"amount":25,"recognition_pct":1,"annual_return_pct":.1,"issuance_cost":1,"dilution_pct":.05,"implementation_months":4},
          "debt":{"amount":25,"recognition_pct":.8,"coupon_pct":.08,"issuance_cost":1,"qualifies":True,"implementation_months":3}}
        res=client.post("/capital-decision",json=payload)
        self.assertEqual(res.status_code,200)
        self.assertEqual(len(res.json()["options"]),3)

    def test_empty_portfolio_rejected(self):
        bad_payload = self.sample_payload.copy()
        bad_payload["risks"] = []
        res = client.post("/simulate", json=bad_payload)
        self.assertEqual(res.status_code, 422)

    def test_invalid_qs_range_rejected(self):
        bad_payload = self.sample_payload.copy()
        bad_payload["qs_pct"] = 1.5  # > 100%
        res = client.post("/simulate", json=bad_payload)
        self.assertEqual(res.status_code, 422)

    # ----------------------------------------------------------
    # Tranche 1: zero values, missing values, bad numbers
    # ----------------------------------------------------------

    def ui_style_payload(self, qs, comm):
        """The kind of request the dashboard sends (settings inside a 'treaty' block)."""
        return {
            "risks": [{
                "risk_id": "Risk 001", "sum_insured": 1_000_000,
                "gross_premium": 100_000, "claim_amount": 60_000
            }],
            "treaty": {"quota_share_pct": qs, "ceding_commission_pct": comm}
        }

    def test_zero_quota_share_is_respected(self):
        # Before the fix, 0% silently became 40%.
        payload = self.sample_payload.copy()
        payload["qs_pct"] = 0.0
        res = client.post("/simulate", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["reinsurer"]["premium_ceded"], 0)
        self.assertEqual(data["reinsurer"]["claims_ceded"], 0)
        self.assertEqual(data["cedant"]["premium_retained"], 225_000)

    def test_zero_commission_is_respected(self):
        # Before the fix, 0% commission silently became 30%.
        payload = self.sample_payload.copy()
        payload["ceding_comm_pct"] = 0.0
        res = client.post("/simulate", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["cedant"]["commission_received"], 0)
        self.assertEqual(data["treaty"]["ceding_commission_pct"], 0.0)

    def test_zero_values_inside_treaty_block_are_respected(self):
        res = client.post("/simulate", json=self.ui_style_payload(0.0, 0.0))
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["reinsurer"]["premium_ceded"], 0)
        self.assertEqual(data["cedant"]["commission_received"], 0)

    def test_normal_values_inside_treaty_block(self):
        res = client.post("/simulate", json=self.ui_style_payload(0.40, 0.30))
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["reinsurer"]["premium_ceded"], 40_000)
        self.assertEqual(data["cedant"]["commission_received"], 12_000)

    def test_missing_quota_share_is_rejected_not_defaulted(self):
        payload = self.ui_style_payload(None, 0.30)  # blank field arrives as null
        res = client.post("/simulate", json=payload)
        self.assertEqual(res.status_code, 422)
        self.assertIn("Quota Share", res.json()["detail"])

    def test_missing_commission_is_rejected_not_defaulted(self):
        payload = self.ui_style_payload(0.40, None)
        res = client.post("/simulate", json=payload)
        self.assertEqual(res.status_code, 422)
        self.assertIn("commission", res.json()["detail"].lower())

    def test_missing_premium_or_claim_is_rejected(self):
        no_claim = self.ui_style_payload(0.40, 0.30)
        del no_claim["risks"][0]["claim_amount"]
        self.assertEqual(client.post("/simulate", json=no_claim).status_code, 422)

        no_premium = self.ui_style_payload(0.40, 0.30)
        del no_premium["risks"][0]["gross_premium"]
        self.assertEqual(client.post("/simulate", json=no_premium).status_code, 422)

    def test_missing_sum_insured_is_rejected(self):
        payload = self.ui_style_payload(0.40, 0.30)
        del payload["risks"][0]["sum_insured"]
        self.assertEqual(client.post("/simulate", json=payload).status_code, 422)

    def test_negative_amounts_are_rejected(self):
        for field in ("gross_premium", "claim_amount", "sum_insured"):
            payload = self.ui_style_payload(0.40, 0.30)
            payload["risks"][0][field] = -1
            self.assertEqual(client.post("/simulate", json=payload).status_code, 422)

    def test_nan_is_rejected(self):
        body = (
            '{"risks": [{"risk_id": "A", "sum_insured": 1000, '
            '"gross_premium": NaN, "claim_amount": 10}], '
            '"qs_pct": 0.4, "ceding_comm_pct": 0.3}'
        )
        res = client.post("/simulate", content=body, headers={"Content-Type": "application/json"})
        self.assertEqual(res.status_code, 422)
        self.assertIsInstance(res.json()["detail"], str)

    def test_automatic_risk_ids_use_three_digits(self):
        payload = {
            "risks": [
                {"sum_insured": 1000, "premium": 100, "claim": 0} for _ in range(10)
            ],
            "qs_pct": 0.40, "ceding_comm_pct": 0.30
        }
        res = client.post("/simulate", json=payload)
        self.assertEqual(res.status_code, 200)
        ids = [item["risk"]["risk_id"] for item in res.json()["risks"]]
        self.assertEqual(ids[0], "Risk 001")
        self.assertEqual(ids[9], "Risk 010")

    def test_odd_cents_reconcile_through_the_api(self):
        payload = {
            "risks": [
                {"risk_id": f"R{i}", "sum_insured": 1000,
                 "premium": 100.05 + i * 0.01, "claim": 33.33 + i * 0.07}
                for i in range(100)
            ],
            "qs_pct": 0.35, "ceding_comm_pct": 0.275
        }
        data = client.post("/simulate", json=payload).json()
        self.assertEqual(data["reconciliation"]["premium_difference"], 0)
        self.assertEqual(data["reconciliation"]["claims_difference"], 0)
        self.assertEqual(data["reconciliation"]["result_difference"], 0)

    def test_commission_sensitivity_missing_claim_rejected(self):
        payload = {
            "risks": [{"sum_insured": 1000, "premium": 100}],
            "qs_pct": 0.40, "commission_rates": [0.20]
        }
        res = client.post("/commission-sensitivity", json=payload)
        self.assertEqual(res.status_code, 422)


if __name__ == "__main__":
    unittest.main()
