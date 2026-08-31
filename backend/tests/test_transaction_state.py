from app.core.transaction_state import (
    verify_refund_transaction,
    TransactionVerificationResult
)


def test_completely_valid_transaction_verified():
    """1. Verify completely valid transaction request passes all verification checks."""
    res = verify_refund_transaction(
        requested_payment_id="pay_123456",
        requested_refund_amount=5000,
        authoritative_payment_id="pay_123456",
        authoritative_payment_amount=10000,
        authoritative_refundable_amount=10000,
        requested_currency="INR",
        authoritative_currency="INR",
        authoritative_payment_status="captured",
        requested_original_payment_amount=10000
    )
    assert isinstance(res, TransactionVerificationResult)
    assert res.verified is True
    assert res.reason == "VERIFICATION_SUCCESS"
    assert len(res.mismatches) == 0
    assert len(res.checks_performed) == 7


def test_payment_id_mismatch_rejected():
    """2. Verify payment ID mismatch is rejected."""
    res = verify_refund_transaction(
        requested_payment_id="pay_WRONG_999",
        requested_refund_amount=5000,
        authoritative_payment_id="pay_123456",
        authoritative_payment_amount=10000,
        authoritative_refundable_amount=10000,
        requested_currency="INR",
        authoritative_currency="INR",
        authoritative_payment_status="captured"
    )
    assert res.verified is False
    assert res.reason == "PAYMENT_ID_MISMATCH"
    assert any("Payment ID mismatch" in m for m in res.mismatches)


def test_amount_mismatch_rejected():
    """3. Verify original payment amount mismatch is rejected."""
    res = verify_refund_transaction(
        requested_payment_id="pay_123456",
        requested_refund_amount=5000,
        authoritative_payment_id="pay_123456",
        authoritative_payment_amount=10000,
        authoritative_refundable_amount=10000,
        requested_original_payment_amount=8000,  # Mismatch: requested 8000 vs auth 10000
        requested_currency="INR",
        authoritative_currency="INR",
        authoritative_payment_status="captured"
    )
    assert res.verified is False
    assert res.reason == "AMOUNT_MISMATCH"
    assert any("Original payment amount mismatch" in m for m in res.mismatches)


def test_refund_amount_greater_than_refundable_rejected():
    """4. Verify refund amount greater than refundable balance is rejected."""
    res = verify_refund_transaction(
        requested_payment_id="pay_123456",
        requested_refund_amount=12000,  # Exceeds refundable 10000
        authoritative_payment_id="pay_123456",
        authoritative_payment_amount=10000,
        authoritative_refundable_amount=10000,
        requested_currency="INR",
        authoritative_currency="INR",
        authoritative_payment_status="captured"
    )
    assert res.verified is False
    assert res.reason == "REFUND_AMOUNT_INVALID"
    assert any("exceeds authoritative refundable balance" in m for m in res.mismatches)


def test_currency_mismatch_rejected():
    """5. Verify currency mismatch is rejected."""
    res = verify_refund_transaction(
        requested_payment_id="pay_123456",
        requested_refund_amount=5000,
        authoritative_payment_id="pay_123456",
        authoritative_payment_amount=10000,
        authoritative_refundable_amount=10000,
        requested_currency="USD",       # Mismatch vs INR
        authoritative_currency="INR",
        authoritative_payment_status="captured"
    )
    assert res.verified is False
    assert res.reason == "CURRENCY_MISMATCH"
    assert any("Currency mismatch" in m for m in res.mismatches)


def test_invalid_payment_state_rejected():
    """6. Verify payment in unrefundable status (e.g. failed/created) is rejected."""
    res = verify_refund_transaction(
        requested_payment_id="pay_123456",
        requested_refund_amount=5000,
        authoritative_payment_id="pay_123456",
        authoritative_payment_amount=10000,
        authoritative_refundable_amount=10000,
        requested_currency="INR",
        authoritative_currency="INR",
        authoritative_payment_status="failed"
    )
    assert res.verified is False
    assert res.reason == "INVALID_PAYMENT_STATE"
    assert any("not in refundable states" in m for m in res.mismatches)


def test_missing_transaction_information_rejected():
    """7. Verify missing payment ID is rejected."""
    res = verify_refund_transaction(
        requested_payment_id="",
        requested_refund_amount=5000,
        authoritative_payment_id="pay_123456",
        authoritative_payment_amount=10000,
        authoritative_refundable_amount=10000,
        requested_currency="INR",
        authoritative_currency="INR",
        authoritative_payment_status="captured"
    )
    assert res.verified is False
    assert res.reason == "MISSING_TRANSACTION_INFO"
    assert any("Missing requested payment ID" in m for m in res.mismatches)


def test_multiple_mismatches_reported_clearly():
    """8. Verify multiple simultaneous mismatches are all collected and reported."""
    res = verify_refund_transaction(
        requested_payment_id="pay_WRONG",    # ID Mismatch
        requested_refund_amount=15000,        # Refund Exceeds Refundable
        authoritative_payment_id="pay_RIGHT",
        authoritative_payment_amount=10000,
        authoritative_refundable_amount=10000,
        requested_currency="EUR",             # Currency Mismatch
        authoritative_currency="INR",
        authoritative_payment_status="failed" # Invalid State
    )
    assert res.verified is False
    assert res.reason == "MULTIPLE_MISMATCHES"
    assert len(res.mismatches) == 4
