from dataclasses import dataclass, field
from typing import List, Optional, Set

# Allowed payment states eligible for refund
REFUNDABLE_PAYMENT_STATES: Set[str] = {"captured", "paid"}


@dataclass
class PolicyEvaluationResult:
    allowed: bool
    reason: str
    rules_checked: List[str] = field(default_factory=list)


def evaluate_refund_policy(
    refund_amount: int,
    original_payment_amount: int,
    refund_currency: Optional[str],
    original_payment_currency: Optional[str],
    payment_status: Optional[str]
) -> PolicyEvaluationResult:
    """
    Deterministically evaluates refund operation policy rules.
    Does not make external API calls or depend on LLM evaluation.
    """
    rules_checked = [
        "REFUND_AMOUNT_POSITIVE",
        "REFUND_AMOUNT_LE_PAYMENT",
        "CURRENCY_PRESENT",
        "CURRENCY_MATCH",
        "PAYMENT_STATE_REFUNDABLE"
    ]

    # Rule 1: Refund amount must be greater than 0
    if refund_amount <= 0:
        return PolicyEvaluationResult(
            allowed=False,
            reason=f"Refund amount must be greater than 0 (provided: {refund_amount}).",
            rules_checked=rules_checked
        )

    # Rule 2: Refund amount must not exceed original payment amount
    if refund_amount > original_payment_amount:
        return PolicyEvaluationResult(
            allowed=False,
            reason=f"Refund amount ({refund_amount}) exceeds original payment amount ({original_payment_amount}).",
            rules_checked=rules_checked
        )

    # Rule 3: Currency must be present
    if not refund_currency or not refund_currency.strip():
        return PolicyEvaluationResult(
            allowed=False,
            reason="Refund currency is required and cannot be empty.",
            rules_checked=rules_checked
        )

    # Rule 4: Currency must match original payment currency
    ref_curr = refund_currency.strip().upper()
    orig_curr = (original_payment_currency or "").strip().upper()
    if ref_curr != orig_curr:
        return PolicyEvaluationResult(
            allowed=False,
            reason=f"Refund currency ({ref_curr}) does not match payment currency ({orig_curr}).",
            rules_checked=rules_checked
        )

    # Rule 5: Payment must be in a refundable/captured state
    norm_status = (payment_status or "").strip().lower()
    if norm_status not in REFUNDABLE_PAYMENT_STATES:
        return PolicyEvaluationResult(
            allowed=False,
            reason=f"Payment status '{payment_status}' is not in refundable states: {sorted(list(REFUNDABLE_PAYMENT_STATES))}.",
            rules_checked=rules_checked
        )

    # All policy checks passed
    return PolicyEvaluationResult(
        allowed=True,
        reason="Refund request satisfies all policy rules.",
        rules_checked=rules_checked
    )
