from app.core.policy import evaluate_refund_policy, PolicyEvaluationResult


def test_valid_refund_allowed():
    """Verify valid refund meeting all criteria is allowed."""
    res = evaluate_refund_policy(
        refund_amount=5000,
        original_payment_amount=10000,
        refund_currency="INR",
        original_payment_currency="INR",
        payment_status="captured"
    )
    assert isinstance(res, PolicyEvaluationResult)
    assert res.allowed is True
    assert "satisfies all policy rules" in res.reason
    assert len(res.rules_checked) == 5


def test_valid_full_refund_allowed():
    """Verify full refund matching payment amount is allowed."""
    res = evaluate_refund_policy(
        refund_amount=10000,
        original_payment_amount=10000,
        refund_currency="INR",
        original_payment_currency="INR",
        payment_status="paid"
    )
    assert res.allowed is True


def test_zero_refund_denied():
    """Verify refund amount of 0 is denied."""
    res = evaluate_refund_policy(
        refund_amount=0,
        original_payment_amount=10000,
        refund_currency="INR",
        original_payment_currency="INR",
        payment_status="captured"
    )
    assert res.allowed is False
    assert "greater than 0" in res.reason


def test_negative_refund_denied():
    """Verify negative refund amount is denied."""
    res = evaluate_refund_policy(
        refund_amount=-500,
        original_payment_amount=10000,
        refund_currency="INR",
        original_payment_currency="INR",
        payment_status="captured"
    )
    assert res.allowed is False
    assert "greater than 0" in res.reason


def test_refund_greater_than_payment_denied():
    """Verify refund amount exceeding original payment is denied."""
    res = evaluate_refund_policy(
        refund_amount=15000,
        original_payment_amount=10000,
        refund_currency="INR",
        original_payment_currency="INR",
        payment_status="captured"
    )
    assert res.allowed is False
    assert "exceeds original payment amount" in res.reason


def test_currency_mismatch_denied():
    """Verify refund with mismatched currency is denied."""
    res = evaluate_refund_policy(
        refund_amount=5000,
        original_payment_amount=10000,
        refund_currency="USD",
        original_payment_currency="INR",
        payment_status="captured"
    )
    assert res.allowed is False
    assert "does not match payment currency" in res.reason


def test_missing_currency_denied():
    """Verify refund with missing/empty currency is denied."""
    res = evaluate_refund_policy(
        refund_amount=5000,
        original_payment_amount=10000,
        refund_currency="",
        original_payment_currency="INR",
        payment_status="captured"
    )
    assert res.allowed is False
    assert "required and cannot be empty" in res.reason


def test_invalid_payment_state_denied():
    """Verify refund for payment in unrefundable state (e.g. pending/failed) is denied."""
    for state in ["created", "failed", "pending", "refunded"]:
        res = evaluate_refund_policy(
            refund_amount=5000,
            original_payment_amount=10000,
            refund_currency="INR",
            original_payment_currency="INR",
            payment_status=state
        )
        assert res.allowed is False
        assert "not in refundable states" in res.reason
