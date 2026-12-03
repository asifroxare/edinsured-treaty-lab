"""
EdInsured Treaty Lab
Quota Share Treaty Engine — V0.1

Purpose:
Calculate the financial distribution of a Quota Share treaty
between Cedant and Reinsurer.

V0.1 supports:
- Gross premium
- Gross claims
- Quota Share %
- Ceding commission %
- Cedant expenses
- Reinsurer expenses
"""

import math


def check_amount(name, value):
    """Stop bad money amounts early: must be a real number, finite, not negative."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number.")
    if not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number.")
    if value < 0:
        raise ValueError(f"{name} cannot be negative.")


def check_percentage(name, value):
    """Stop bad percentages early: a real number between 0 and 1 (0% to 100%)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number between 0% and 100%.")
    if not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError(f"{name} must be between 0% and 100%.")


def clean(value):
    """Round to cents and turn -0.0 into 0.0 so a zero never shows as -0.00."""
    return round(value, 2) + 0.0


def calculate_quota_share(
    gross_premium,
    gross_claims,
    qs_pct,
    ceding_comm_pct,
    cedant_expenses=0.0,
    reinsurer_expenses=0.0
):
    """
    Calculate Quota Share treaty results.

    Percentages must be entered as decimals:
        40% = 0.40
        30% = 0.30
    """

    # --------------------------------------------------
    # 1. INPUT VALIDATION
    # --------------------------------------------------

    check_amount("Gross premium", gross_premium)
    check_amount("Gross claims", gross_claims)
    check_amount("Cedant expenses", cedant_expenses)
    check_amount("Reinsurer expenses", reinsurer_expenses)
    check_percentage("Quota Share percentage", qs_pct)
    check_percentage("Ceding commission", ceding_comm_pct)

    # Work in whole cents from here on, so every figure we show is exact
    # and the parts always add back up to the whole.
    gross_premium = round(gross_premium, 2)
    gross_claims = round(gross_claims, 2)
    cedant_expenses = round(cedant_expenses, 2)
    reinsurer_expenses = round(reinsurer_expenses, 2)

    # --------------------------------------------------
    # 2. PREMIUM ALLOCATION
    # --------------------------------------------------

    premium_ceded = round(gross_premium * qs_pct, 2)

    # Retained = whatever is left, so ceded + retained is always the gross.
    premium_retained = round(gross_premium - premium_ceded, 2)

    # --------------------------------------------------
    # 3. CLAIM ALLOCATION
    # --------------------------------------------------

    claims_ceded = round(gross_claims * qs_pct, 2)

    claims_retained = round(gross_claims - claims_ceded, 2)

    # --------------------------------------------------
    # 4. CEDING COMMISSION
    # --------------------------------------------------

    ceding_commission = round(premium_ceded * ceding_comm_pct, 2)

    # --------------------------------------------------
    # 5. GROSS PORTFOLIO METRICS
    # --------------------------------------------------

    if gross_premium > 0:
        gross_loss_ratio = (gross_claims / gross_premium) * 100
    else:
        gross_loss_ratio = 0.0

    gross_underwriting_result = (
        gross_premium
        - gross_claims
        - cedant_expenses
    )

    # --------------------------------------------------
    # 6. CEDANT RESULT
    # --------------------------------------------------

    cedant_result = (
        premium_retained
        + ceding_commission
        - claims_retained
        - cedant_expenses
    )

    if premium_retained > 0:
        cedant_loss_ratio = (
            claims_retained / premium_retained
        ) * 100
    else:
        cedant_loss_ratio = 0.0

    # --------------------------------------------------
    # 7. REINSURER RESULT
    # --------------------------------------------------

    reinsurer_result = (
        premium_ceded
        - ceding_commission
        - claims_ceded
        - reinsurer_expenses
    )

    if premium_ceded > 0:
        reinsurer_loss_ratio = (
            claims_ceded / premium_ceded
        ) * 100
    else:
        reinsurer_loss_ratio = 0.0

    # --------------------------------------------------
    # 8. COMBINED ECONOMICS
    # --------------------------------------------------

    cedant_result = clean(cedant_result)
    reinsurer_result = clean(reinsurer_result)
    combined_result = clean(cedant_result + reinsurer_result)

    # --------------------------------------------------
    # 9. RETURN STRUCTURED RESULTS
    # --------------------------------------------------

    return {

        "inputs": {
            "gross_premium": round(gross_premium, 2),
            "gross_claims": round(gross_claims, 2),
            "qs_pct": qs_pct,
            "ceding_comm_pct": ceding_comm_pct,
            "cedant_expenses": round(cedant_expenses, 2),
            "reinsurer_expenses": round(reinsurer_expenses, 2)
        },

        "gross_metrics": {
            "gross_loss_ratio_pct": round(gross_loss_ratio, 2),
            "gross_underwriting_result": round(
                gross_underwriting_result, 2
            )
        },

        "cedant_metrics": {
            "premium_retained": round(
                premium_retained, 2
            ),
            "claims_retained": round(
                claims_retained, 2
            ),
            "ceding_commission_received": round(
                ceding_commission, 2
            ),
            "cedant_expenses": round(
                cedant_expenses, 2
            ),
            "cedant_net_result": round(
                cedant_result, 2
            ),
            "net_loss_ratio_pct": round(
                cedant_loss_ratio, 2
            )
        },

        "reinsurer_metrics": {
            "premium_ceded": round(
                premium_ceded, 2
            ),
            "claims_ceded": round(
                claims_ceded, 2
            ),
            "ceding_commission_paid": round(
                ceding_commission, 2
            ),
            "reinsurer_expenses": round(
                reinsurer_expenses, 2
            ),
            "reinsurer_net_result": round(
                reinsurer_result, 2
            ),
            "reinsurer_loss_ratio_pct": round(
                reinsurer_loss_ratio, 2
            )
        },

        "combined_economics": {
            "combined_result": round(
                combined_result, 2
            )
        }
    }