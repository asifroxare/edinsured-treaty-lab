"""Commission sensitivity analysis kept separate from the validated QS engine."""

from portfolio_simulator import simulate_portfolio


def analyze_commission_sensitivity(
    risks,
    qs_pct,
    commission_rates,
    cedant_expenses=0.0,
    reinsurer_expenses=0.0,
):
    if not commission_rates:
        raise ValueError("At least one commission rate is required.")
    if any(rate < 0 or rate > 1 for rate in commission_rates):
        raise ValueError("Commission rates must be between 0% and 100%.")

    rows = []
    for rate in sorted(set(commission_rates)):
        result = simulate_portfolio(
            risks=risks,
            qs_pct=qs_pct,
            ceding_comm_pct=rate,
            cedant_expenses=cedant_expenses,
            reinsurer_expenses=reinsurer_expenses,
        )
        ceded_premium = result["reinsurer"]["premium_ceded"]
        reinsurer_result = result["reinsurer"]["net_result"]

        if ceded_premium > 0:
            margin_pct = reinsurer_result / ceded_premium * 100
            break_even_pct = (
                ceded_premium
                - result["reinsurer"]["claims_ceded"]
                - result["reinsurer"]["expenses"]
            ) / ceded_premium * 100
            headroom_pct = break_even_pct - rate * 100
            if abs(reinsurer_result) < 0.005:
                indication = "Break-even at observed experience"
            elif reinsurer_result > 0:
                indication = "Positive margin at observed experience"
            else:
                indication = "Negative margin at observed experience"
        else:
            margin_pct = break_even_pct = headroom_pct = None
            indication = "Not applicable — no ceded premium"

        rows.append({
            "commission_pct": round(rate * 100, 2),
            "commission_amount": result["cedant"]["commission_received"],
            "cedant_result": result["cedant"]["net_result"],
            "reinsurer_result": reinsurer_result,
            "reinsurer_margin_pct": None if margin_pct is None else round(margin_pct, 2),
            "break_even_commission_pct": None if break_even_pct is None else round(break_even_pct, 2),
            "headroom_to_break_even_pct": None if headroom_pct is None else round(headroom_pct, 2),
            "portfolio_indication": indication,
        })

    return {"rows": rows, "basis": "Observed portfolio experience; not a universal pricing recommendation."}
