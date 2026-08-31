from dataclasses import dataclass, field
from typing import List, Optional, Set

REFUNDABLE_STATUSES: Set[str] = {"captured", "paid"}


@dataclass
class TransactionVerificationResult:
    verified: bool
    reason: str
    checks_performed: List[str] = field(default_factory=list)
    mismatches: List[str] = field(default_factory=list)


def verify_refund_transaction(
    requested_payment_id: Optional[str],
    requested_refund_amount: int,
    authoritative_payment_id: Optional[str],
    authoritative_payment_amount: int,
    authoritative_refundable_amount: int,
    requested_currency: Optional[str] = None,
    authoritative_currency: Optional[str] = None,
    authoritative_payment_status: Optional[str] = None,
    requested_original_payment_amount: Optional[int] = None
) -> TransactionVerificationResult:
    """
    Deterministically verifies an AI agent requested refund operation against authoritative database record.
    Pure python evaluation without database mutation or network requests.
    """
    checks_performed = [
        "TRANSACTION_INFO_PRESENT",
        "PAYMENT_ID_MATCH",
        "PAYMENT_AMOUNT_MATCH",
        "REFUND_AMOUNT_POSITIVE",
        "REFUND_AMOUNT_VALID",
        "CURRENCY_MATCH",
        "PAYMENT_STATUS_REFUNDABLE"
    ]
    mismatches: List[str] = []

    # Check 1: Required transaction information present
    if not requested_payment_id or not str(requested_payment_id).strip():
        mismatches.append("Missing requested payment ID.")
    if not authoritative_payment_id or not str(authoritative_payment_id).strip():
        mismatches.append("Missing authoritative payment ID.")

    # Check 2: Payment ID matches
    if (
        requested_payment_id
        and authoritative_payment_id
        and str(requested_payment_id).strip() != str(authoritative_payment_id).strip()
    ):
        mismatches.append(
            f"Payment ID mismatch: requested '{requested_payment_id}', authoritative '{authoritative_payment_id}'."
        )

    # Check 3: Original payment amount matches (if requested amount provided)
    if (
        requested_original_payment_amount is not None
        and requested_original_payment_amount != authoritative_payment_amount
    ):
        mismatches.append(
            f"Original payment amount mismatch: requested {requested_original_payment_amount}, authoritative {authoritative_payment_amount}."
        )

    # Check 4: Refund amount is positive
    if requested_refund_amount <= 0:
        mismatches.append(f"Refund amount must be positive (provided {requested_refund_amount}).")

    # Check 5: Refund amount does not exceed authoritative refundable amount
    if requested_refund_amount > authoritative_refundable_amount:
        mismatches.append(
            f"Refund amount {requested_refund_amount} exceeds authoritative refundable balance {authoritative_refundable_amount}."
        )

    # Check 6: Currency matches
    if requested_currency or authoritative_currency:
        req_curr = (requested_currency or "").strip().upper()
        auth_curr = (authoritative_currency or "").strip().upper()
        if not req_curr:
            mismatches.append("Missing requested currency.")
        elif not auth_curr:
            mismatches.append("Missing authoritative currency.")
        elif req_curr != auth_curr:
            mismatches.append(f"Currency mismatch: requested '{req_curr}', authoritative '{auth_curr}'.")

    # Check 7: Payment status is refundable/captured
    norm_status = (authoritative_payment_status or "").strip().lower()
    if norm_status not in REFUNDABLE_STATUSES:
        mismatches.append(
            f"Payment status '{authoritative_payment_status}' is not in refundable states: {sorted(list(REFUNDABLE_STATUSES))}."
        )

    verified = len(mismatches) == 0

    if verified:
        reason = "VERIFICATION_SUCCESS"
    elif len(mismatches) == 1:
        # Determine concise summary reason code
        err_msg = mismatches[0]
        if "Payment ID mismatch" in err_msg:
            reason = "PAYMENT_ID_MISMATCH"
        elif "Original payment amount mismatch" in err_msg:
            reason = "AMOUNT_MISMATCH"
        elif "exceeds authoritative" in err_msg or "must be positive" in err_msg:
            reason = "REFUND_AMOUNT_INVALID"
        elif "Currency mismatch" in err_msg or "Missing requested currency" in err_msg:
            reason = "CURRENCY_MISMATCH"
        elif "not in refundable states" in err_msg:
            reason = "INVALID_PAYMENT_STATE"
        else:
            reason = "MISSING_TRANSACTION_INFO"
    else:
        reason = "MULTIPLE_MISMATCHES"

    return TransactionVerificationResult(
        verified=verified,
        reason=reason,
        checks_performed=checks_performed,
        mismatches=mismatches
    )
