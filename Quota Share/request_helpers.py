"""
EdInsured Treaty Lab
Small helpers used by api.py.

They live in their own file so they can be tested without starting the web server.
"""


def first_given(*values):
    """
    Return the first value that was actually supplied (is not None).

    IMPORTANT: 0 and 0.0 count as supplied values. A user who enters
    0% must get 0%, not a default. (Using Python's "or" would skip the 0.)
    """
    for value in values:
        if value is not None:
            return value
    return None


def treaty_field(treaty, name):
    """Read one setting from the optional 'treaty' block, or None if it is not there."""
    if treaty is None:
        return None
    return getattr(treaty, name, None)


def build_risk_list(raw_risks):
    """
    Turn the risks received by the API into the plain dictionaries the
    simulator expects. Accepts the alternative field names the frontend uses.

    Raises ValueError if a risk has no premium or no claim, so a missing
    number is reported instead of silently treated as zero.
    """
    risks = []

    for index, r in enumerate(raw_risks):
        risk_id = r.risk_id or r.id or f"Risk {index + 1:03d}"

        premium = first_given(r.premium, r.gross_premium)
        if premium is None:
            raise ValueError(f"{risk_id}: premium is required.")

        claim = first_given(r.claim, r.claim_amount, r.gross_claim)
        if claim is None:
            raise ValueError(f"{risk_id}: claim is required (enter 0 if there is no claim).")

        earned_premium = first_given(r.gross_earned_premium, premium)

        risks.append({
            "risk_id": risk_id,
            "sum_insured": float(r.sum_insured),
            "premium": float(premium),
            "gross_earned_premium": float(earned_premium),
            "claim": float(claim),
        })

    return risks


def format_validation_errors(errors):
    """
    Turn FastAPI's list of validation problems into one short, readable sentence.

    We deliberately do NOT include the value the user sent. Echoing it back can
    crash the error response (for example when the value is NaN, which JSON cannot carry).
    """
    messages = []

    for error in errors:
        location = [str(part) for part in error.get("loc", []) if part != "body"]
        field = ".".join(location) if location else "request"
        messages.append(f"{field}: {error.get('msg', 'Invalid value')}")

    if not messages:
        return "The request contained invalid values."

    return "; ".join(messages)
