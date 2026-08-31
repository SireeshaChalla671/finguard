from dataclasses import dataclass, field
from typing import List
from enum import Enum


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


@dataclass
class RiskEvaluationResult:
    risk_score: int
    risk_level: str
    reasons: List[str] = field(default_factory=list)


def calculate_refund_risk(
    refund_amount: int,
    original_payment_amount: int,
    is_repeated_attempt: bool = False,
    has_optional_context: bool = True
) -> RiskEvaluationResult:
    """
    Calculates deterministic risk score and risk level for a refund operation.
    No LLM calls or external network dependencies.
    """
    score = 0
    reasons: List[str] = []

    # Factor 1: Base refund operation (+10)
    score += 10
    reasons.append("Base refund operation (+10)")

    # Factor 2: Refund amount >= 50% of original payment (+20)
    if original_payment_amount > 0 and refund_amount >= (original_payment_amount * 0.5):
        score += 20
        reasons.append("Refund amount is 50% or more of original payment (+20)")

    # Factor 3: Refund amount == 100% of original payment (+10)
    if original_payment_amount > 0 and refund_amount == original_payment_amount:
        score += 10
        reasons.append("Full refund (100%) requested (+10)")

    # Factor 4: Multiple/repeated attempt (+20)
    if is_repeated_attempt:
        score += 20
        reasons.append("Multiple or repeated refund attempt (+20)")

    # Factor 5: Missing optional context (+10)
    if not has_optional_context:
        score += 10
        reasons.append("Missing optional context (+10)")

    # Cap score at 100
    final_score = min(score, 100)

    # Determine Risk Level
    if final_score <= 30:
        level = RiskLevel.LOW.value
    elif final_score <= 60:
        level = RiskLevel.MEDIUM.value
    else:
        level = RiskLevel.HIGH.value

    return RiskEvaluationResult(
        risk_score=final_score,
        risk_level=level,
        reasons=reasons
    )
