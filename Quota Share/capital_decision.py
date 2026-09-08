"""Jurisdiction-neutral capital decision calculations. No regulatory assumptions."""

def compare_capital_options(current_capital, required_capital, target_ratio_pct,
                            qs, equity, debt):
    if current_capital < 0 or required_capital <= 0 or target_ratio_pct < 0:
        raise ValueError("Capital must be non-negative and required capital must be greater than zero.")

    def pct(value):
        if not 0 <= value <= 1:
            raise ValueError("Recognition, haircut and cost percentages must be between 0% and 100%.")
        return value

    qs_relief = qs["gross_relief"] * pct(qs["recognition_pct"]) * (1 - pct(qs["counterparty_haircut_pct"]))
    equity_recognised = equity["amount"] * pct(equity["recognition_pct"])
    debt_recognised = debt["amount"] * pct(debt["recognition_pct"]) if debt["qualifies"] else 0.0

    options = [
        ("Quota Share", current_capital, max(required_capital - qs_relief, 0.0),
         qs_relief, qs["annual_cost"], qs["implementation_months"], "Required-capital relief"),
        ("Fresh Equity", current_capital + equity_recognised, required_capital,
         equity_recognised, equity["amount"] * pct(equity["annual_return_pct"]) + equity["issuance_cost"],
         equity["implementation_months"], f"Dilution: {equity['dilution_pct'] * 100:.2f}%"),
        ("Subordinated Debt", current_capital + debt_recognised, required_capital,
         debt_recognised, debt["amount"] * pct(debt["coupon_pct"]) + debt["issuance_cost"],
         debt["implementation_months"], "Eligibility confirmed" if debt["qualifies"] else "Not treated as qualifying capital"),
    ]
    rows=[]
    for name, available, required, recognised, cost, months, note in options:
        ratio = None if required == 0 else available / required * 100
        rows.append({"option": name, "recognised_effect": round(recognised, 2),
                     "adjusted_available_capital": round(available, 2),
                     "adjusted_required_capital": round(required, 2),
                     "post_action_ratio_pct": None if ratio is None else round(ratio, 2),
                     "target_met": required == 0 or ratio >= target_ratio_pct,
                     "first_year_cost": round(cost, 2), "implementation_months": months, "note": note})
    return {"baseline_ratio_pct": round(current_capital / required_capital * 100, 2),
            "target_ratio_pct": target_ratio_pct, "options": rows,
            "warning": "Illustrative decision support only. Recognition must be validated under the applicable capital regime."}
