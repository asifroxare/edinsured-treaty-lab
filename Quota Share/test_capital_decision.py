import unittest
from capital_decision import compare_capital_options

class TestCapitalDecision(unittest.TestCase):
    def test_user_supplied_recognition(self):
        result=compare_capital_options(80,100,100,
          {"gross_relief":30,"recognition_pct":.8,"counterparty_haircut_pct":.25,"annual_cost":5,"implementation_months":2},
          {"amount":25,"recognition_pct":1,"annual_return_pct":.1,"issuance_cost":1,"dilution_pct":.05,"implementation_months":4},
          {"amount":25,"recognition_pct":.8,"coupon_pct":.08,"issuance_cost":1,"qualifies":True,"implementation_months":3})
        self.assertEqual(result["options"][0]["recognised_effect"],18)
        self.assertEqual(result["options"][0]["post_action_ratio_pct"],97.56)
        self.assertEqual(result["options"][1]["post_action_ratio_pct"],105)
        self.assertEqual(result["options"][2]["post_action_ratio_pct"],100)

    def test_nonqualifying_debt_gets_zero_recognition(self):
        base={"gross_relief":0,"recognition_pct":0,"counterparty_haircut_pct":0,"annual_cost":0,"implementation_months":0}
        eq={"amount":0,"recognition_pct":0,"annual_return_pct":0,"issuance_cost":0,"dilution_pct":0,"implementation_months":0}
        debt={"amount":50,"recognition_pct":1,"coupon_pct":.08,"issuance_cost":0,"qualifies":False,"implementation_months":1}
        self.assertEqual(compare_capital_options(80,100,100,base,eq,debt)["options"][2]["recognised_effect"],0)
