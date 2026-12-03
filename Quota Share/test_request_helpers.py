"""
Tests for request_helpers.py (the logic that picks values out of an API request).
"""

import unittest
from types import SimpleNamespace

from request_helpers import first_given, treaty_field, build_risk_list, format_validation_errors


def make_risk(**changes):
    """A stand-in for a risk received by the API."""
    values = dict(
        risk_id=None, id=None, sum_insured=1_000_000,
        premium=None, gross_premium=None, gross_earned_premium=None,
        claim=None, claim_amount=None, gross_claim=None
    )
    values.update(changes)
    return SimpleNamespace(**values)


class TestFirstGiven(unittest.TestCase):

    def test_zero_is_a_real_value(self):
        # This is the 0%-becomes-40% bug: zero must NOT be skipped.
        self.assertEqual(first_given(0.0, 0.40), 0.0)
        self.assertEqual(first_given(None, 0, 0.40), 0)

    def test_skips_none_and_returns_first_value(self):
        self.assertEqual(first_given(None, None, 0.25, 0.5), 0.25)

    def test_all_none_gives_none(self):
        self.assertIsNone(first_given(None, None))
        self.assertIsNone(first_given())


class TestTreatyField(unittest.TestCase):

    def test_missing_treaty_block(self):
        self.assertIsNone(treaty_field(None, "qs_pct"))

    def test_reads_value_including_zero(self):
        treaty = SimpleNamespace(qs_pct=0.0, treaty_limit=None)
        self.assertEqual(treaty_field(treaty, "qs_pct"), 0.0)
        self.assertIsNone(treaty_field(treaty, "treaty_limit"))
        self.assertIsNone(treaty_field(treaty, "not_a_field"))


class TestBuildRiskList(unittest.TestCase):

    def test_alternative_field_names(self):
        risks = build_risk_list([make_risk(gross_premium=100, claim_amount=40)])
        self.assertEqual(risks[0]["premium"], 100.0)
        self.assertEqual(risks[0]["claim"], 40.0)

    def test_zero_claim_is_kept(self):
        risks = build_risk_list([make_risk(premium=100, claim=0, claim_amount=999)])
        self.assertEqual(risks[0]["claim"], 0.0)

    def test_earned_premium_defaults_to_written_but_zero_is_kept(self):
        defaulted = build_risk_list([make_risk(premium=100, claim=0)])
        self.assertEqual(defaulted[0]["gross_earned_premium"], 100.0)

        explicit_zero = build_risk_list(
            [make_risk(premium=100, claim=0, gross_earned_premium=0.0)]
        )
        self.assertEqual(explicit_zero[0]["gross_earned_premium"], 0.0)

    def test_automatic_ids_have_three_digits(self):
        raw = [make_risk(premium=1, claim=0) for _ in range(12)]
        ids = [risk["risk_id"] for risk in build_risk_list(raw)]
        self.assertEqual(ids[0], "Risk 001")
        self.assertEqual(ids[9], "Risk 010")
        self.assertEqual(ids[11], "Risk 012")

    def test_given_id_is_kept(self):
        risks = build_risk_list([make_risk(risk_id="Marine A", premium=1, claim=0)])
        self.assertEqual(risks[0]["risk_id"], "Marine A")

    def test_missing_premium_or_claim_is_an_error(self):
        with self.assertRaises(ValueError):
            build_risk_list([make_risk(claim=10)])
        with self.assertRaises(ValueError):
            build_risk_list([make_risk(premium=10)])


class TestFormatValidationErrors(unittest.TestCase):

    def test_readable_message_without_echoing_the_input(self):
        errors = [{
            "type": "finite_number",
            "loc": ("body", "risks", 0, "gross_premium"),
            "msg": "Input should be a finite number",
            "input": float("nan"),
        }]
        message = format_validation_errors(errors)
        self.assertEqual(message, "risks.0.gross_premium: Input should be a finite number")
        self.assertNotIn("nan", message.lower().replace("finite number", ""))

    def test_several_problems_are_joined(self):
        errors = [
            {"loc": ("body", "qs_pct"), "msg": "Input should be less than or equal to 1"},
            {"loc": ("body", "risks"), "msg": "Field required"},
        ]
        message = format_validation_errors(errors)
        self.assertIn("qs_pct: Input should be less than or equal to 1", message)
        self.assertIn("risks: Field required", message)

    def test_no_errors_gives_a_safe_default(self):
        self.assertEqual(format_validation_errors([]), "The request contained invalid values.")


if __name__ == "__main__":
    unittest.main()
