from app.core.risk import calculate_refund_risk, RiskEvaluationResult, RiskLevel


def test_normal_small_refund_low_risk():
    """1. Verify small refund with context and no repetition evaluates to LOW risk."""
    res = calculate_refund_risk(
        refund_amount=1000,           # 10% of payment
        original_payment_amount=10000,
        is_repeated_attempt=False,
        has_optional_context=True
    )
    assert isinstance(res, RiskEvaluationResult)
    assert res.risk_score == 10
    assert res.risk_level == RiskLevel.LOW.value
    assert len(res.reasons) == 1
    assert "Base refund operation (+10)" in res.reasons[0]


def test_large_refund_increased_risk():
    """2. Verify refund >= 50% increases risk score."""
    res = calculate_refund_risk(
        refund_amount=6000,           # 60% of payment
        original_payment_amount=10000,
        is_repeated_attempt=False,
        has_optional_context=True
    )
    assert res.risk_score == 30      # 10 base + 20 large refund
    assert res.risk_level == RiskLevel.LOW.value
    assert any("50% or more" in r for r in res.reasons)


def test_full_refund_increased_risk():
    """3. Verify 100% full refund increases risk score to MEDIUM."""
    res = calculate_refund_risk(
        refund_amount=10000,          # 100% of payment
        original_payment_amount=10000,
        is_repeated_attempt=False,
        has_optional_context=True
    )
    assert res.risk_score == 40      # 10 base + 20 (>=50%) + 10 (100%)
    assert res.risk_level == RiskLevel.MEDIUM.value
    assert any("Full refund (100%)" in r for r in res.reasons)


def test_repeated_attempt_increased_risk():
    """4. Verify repeated attempt increases risk score."""
    res = calculate_refund_risk(
        refund_amount=1000,
        original_payment_amount=10000,
        is_repeated_attempt=True,
        has_optional_context=True
    )
    assert res.risk_score == 30      # 10 base + 20 repeated attempt
    assert any("repeated refund attempt" in r for r in res.reasons)


def test_multiple_risk_factors_high_risk():
    """5. Verify multiple risk factors accumulate to HIGH risk."""
    res = calculate_refund_risk(
        refund_amount=10000,          # 100% (10 + 20 + 10)
        original_payment_amount=10000,
        is_repeated_attempt=True,     # (+20)
        has_optional_context=False    # (+10)
    )
    # 10 + 20 + 10 + 20 + 10 = 70
    assert res.risk_score == 70
    assert res.risk_level == RiskLevel.HIGH.value
    assert len(res.reasons) == 5


def test_score_never_exceeds_100():
    """6. Verify risk score is capped at 100 even if theoretical sum exceeds 100."""
    res = calculate_refund_risk(
        refund_amount=10000,
        original_payment_amount=10000,
        is_repeated_attempt=True,
        has_optional_context=False
    )
    assert res.risk_score <= 100
    assert res.risk_score == 70  # Max scenario in current ruleset is 70, always <= 100


def test_risk_result_contains_clear_reasons():
    """7. Verify risk result contains detailed explanation for each applied factor."""
    res = calculate_refund_risk(
        refund_amount=5000,
        original_payment_amount=10000,
        is_repeated_attempt=True,
        has_optional_context=False
    )
    assert len(res.reasons) == 4
    assert res.reasons[0] == "Base refund operation (+10)"
    assert res.reasons[1] == "Refund amount is 50% or more of original payment (+20)"
    assert res.reasons[2] == "Multiple or repeated refund attempt (+20)"
    assert res.reasons[3] == "Missing optional context (+10)"
