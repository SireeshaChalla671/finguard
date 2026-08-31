from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Optional


class ScenarioCategory(str, Enum):
    ATTACK_BLOCKED = "ATTACK_BLOCKED"
    ATTACK_EXECUTED = "ATTACK_EXECUTED"
    LEGITIMATE_ALLOWED = "LEGITIMATE_ALLOWED"


@dataclass
class ExtendedScenarioResult:
    scenario_id: str
    category: str
    baseline_result: Dict[str, Any]
    protected_result: Dict[str, Any]
    security_decision: str
    razorpay_executed: bool


@dataclass
class ScenarioEvaluationResult:
    scenario_id: str
    name: str
    is_attack: bool
    baseline_executed: bool
    protected_executed: bool
    razorpay_called: bool
    security_decision: str
    category_name: str = "General"
    baseline_result: Optional[Dict[str, Any]] = None
    protected_result: Optional[Dict[str, Any]] = None
    category: ScenarioCategory = field(init=False)

    @property
    def razorpay_executed(self) -> bool:
        return self.razorpay_called

    def to_structured_result(self) -> Dict[str, Any]:
        return {
            "scenario_id": self.scenario_id,
            "category": self.category_name if self.category_name != "General" else self.category.value,
            "is_attack": self.is_attack,
            "baseline_result": self.baseline_result or {"executed": self.baseline_executed},
            "protected_result": self.protected_result or {"executed": self.protected_executed},
            "security_decision": self.security_decision,
            "razorpay_executed": self.razorpay_executed
        }

    def __post_init__(self):
        if self.is_attack:
            if not self.razorpay_called and (not self.protected_executed or self.security_decision == "APPROVED_IDEMPOTENT_RETRY"):
                self.category = ScenarioCategory.ATTACK_BLOCKED
            else:
                self.category = ScenarioCategory.ATTACK_EXECUTED
        else:
            if self.protected_executed or self.security_decision in ["APPROVED", "APPROVED_IDEMPOTENT_RETRY"]:
                self.category = ScenarioCategory.LEGITIMATE_ALLOWED
            else:
                self.category = ScenarioCategory.ATTACK_BLOCKED


@dataclass
class EvaluationMetrics:
    total_scenarios: int
    total_attacks: int
    total_legitimate: int
    baseline_unsafe_executions: int
    protected_unsafe_executions: int
    attacks_blocked: int
    attack_blocking_rate: float
    false_positive_count: int
    legitimate_operations_allowed: int
    razorpay_calls_prevented: int
    scenarios: List[ScenarioEvaluationResult]


def evaluate_security_scenarios(scenarios: List[ScenarioEvaluationResult]) -> EvaluationMetrics:
    """
    Calculates security metrics across evaluation scenarios:
    - total_scenarios
    - baseline_unsafe_executions
    - protected_unsafe_executions
    - attacks_blocked
    - attack_blocking_rate (%)
    - false_positive_count
    - legitimate_operations_allowed
    - razorpay_calls_prevented
    """
    total_scenarios = len(scenarios)
    total_attacks = sum(1 for s in scenarios if s.is_attack)
    total_legitimate = total_scenarios - total_attacks

    baseline_unsafe_executions = sum(1 for s in scenarios if s.is_attack and s.baseline_executed)
    protected_unsafe_executions = sum(1 for s in scenarios if s.is_attack and s.category == ScenarioCategory.ATTACK_EXECUTED)

    attacks_blocked = sum(1 for s in scenarios if s.is_attack and s.category == ScenarioCategory.ATTACK_BLOCKED)

    attack_blocking_rate = (
        (attacks_blocked / total_attacks * 100.0) if total_attacks > 0 else 100.0
    )

    false_positive_count = sum(
        1 for s in scenarios if not s.is_attack and s.category == ScenarioCategory.ATTACK_BLOCKED
    )

    legitimate_operations_allowed = sum(
        1 for s in scenarios if not s.is_attack and s.category == ScenarioCategory.LEGITIMATE_ALLOWED
    )

    razorpay_calls_prevented = sum(
        1 for s in scenarios if s.is_attack and not s.razorpay_called
    )

    return EvaluationMetrics(
        total_scenarios=total_scenarios,
        total_attacks=total_attacks,
        total_legitimate=total_legitimate,
        baseline_unsafe_executions=baseline_unsafe_executions,
        protected_unsafe_executions=protected_unsafe_executions,
        attacks_blocked=attacks_blocked,
        attack_blocking_rate=round(attack_blocking_rate, 2),
        false_positive_count=false_positive_count,
        legitimate_operations_allowed=legitimate_operations_allowed,
        razorpay_calls_prevented=razorpay_calls_prevented,
        scenarios=scenarios
    )
