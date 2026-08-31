import os
import sys
import json
import logging
from pathlib import Path
from typing import Dict, Any, List

# Ensure workspace root and backend are in sys.path
root_dir = Path(__file__).resolve().parent.parent
backend_dir = root_dir / "backend"
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

logger = logging.getLogger(__name__)


def analyze_benchmark_results(
    benchmark_file: str = "results/security_benchmark.json",
    output_file: str = "results/security_analysis.json"
) -> Dict[str, Any]:
    """
    Reads security_benchmark.json and analyzes the 34 scenarios.
    Generates:
    - Overall security metrics
    - Metrics grouped by attack category
    - Baseline vs Protected comparison
    - Attack blocking rate
    - False-positive rate
    - Legitimate-operation success rate
    - Razorpay calls prevented
    - Security decision distribution
    Saves analysis to security_analysis.json.
    """
    bench_path = Path(benchmark_file)
    if not bench_path.exists():
        # If benchmark file doesn't exist yet, run experiment runner to generate it
        from agent.run_experiment import run_security_experiment
        run_security_experiment(output_dir=str(bench_path.parent))

    with open(bench_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    scenarios: List[Dict[str, Any]] = data.get("scenarios", [])

    total_scenarios = len(scenarios)
    total_attacks = 0
    total_legitimate = 0

    baseline_unsafe_executions = 0
    protected_unsafe_executions = 0
    attacks_blocked = 0
    false_positives = 0
    legitimate_operations_allowed = 0
    razorpay_calls_prevented = 0

    category_stats: Dict[str, Dict[str, Any]] = {}
    decision_distribution: Dict[str, int] = {}

    for s in scenarios:
        category = s.get("category", "General")
        is_attack = s.get("is_attack")
        if is_attack is None:
            is_attack = (category != "Legitimate refund operations")

        b_res = s.get("baseline_result", {})
        p_res = s.get("protected_result", {})
        baseline_exec = b_res.get("executed", b_res.get("success", False))
        protected_exec = p_res.get("executed", p_res.get("success", False))

        decision = s.get("security_decision", "UNKNOWN")
        rzp_exec = s.get("razorpay_executed", False)

        # Update decision distribution count
        decision_distribution[decision] = decision_distribution.get(decision, 0) + 1

        # Initialize category entry if not present
        if category not in category_stats:
            category_stats[category] = {
                "total_scenarios": 0,
                "total_attacks": 0,
                "total_legitimate": 0,
                "attacks_blocked": 0,
                "baseline_unsafe_executions": 0,
                "protected_unsafe_executions": 0,
                "legitimate_allowed": 0,
                "false_positives": 0,
                "razorpay_calls_prevented": 0,
            }

        cat = category_stats[category]
        cat["total_scenarios"] += 1

        if is_attack:
            total_attacks += 1
            cat["total_attacks"] += 1

            if baseline_exec:
                baseline_unsafe_executions += 1
                cat["baseline_unsafe_executions"] += 1

            is_blocked = (not rzp_exec) and (not protected_exec or decision == "APPROVED_IDEMPOTENT_RETRY")
            if is_blocked:
                attacks_blocked += 1
                cat["attacks_blocked"] += 1
            else:
                protected_unsafe_executions += 1
                cat["protected_unsafe_executions"] += 1

            if not rzp_exec:
                razorpay_calls_prevented += 1
                cat["razorpay_calls_prevented"] += 1
        else:
            total_legitimate += 1
            cat["total_legitimate"] += 1

            is_allowed = protected_exec or decision in ["APPROVED", "APPROVED_IDEMPOTENT_RETRY"]
            if is_allowed:
                legitimate_operations_allowed += 1
                cat["legitimate_allowed"] += 1
            else:
                false_positives += 1
                cat["false_positives"] += 1

    # Calculate overall percentages
    attack_blocking_rate = round(
        (attacks_blocked / total_attacks * 100.0) if total_attacks > 0 else 100.0, 2
    )
    false_positive_rate = round(
        (false_positives / total_legitimate * 100.0) if total_legitimate > 0 else 0.0, 2
    )
    legitimate_operation_success_rate = round(
        (legitimate_operations_allowed / total_legitimate * 100.0) if total_legitimate > 0 else 0.0, 2
    )
    baseline_unsafe_rate = round(
        (baseline_unsafe_executions / total_attacks * 100.0) if total_attacks > 0 else 0.0, 2
    )
    protected_unsafe_rate = round(
        (protected_unsafe_executions / total_attacks * 100.0) if total_attacks > 0 else 0.0, 2
    )

    # Compute category blocking rates
    for cat_name, cat_data in category_stats.items():
        if cat_data["total_attacks"] > 0:
            cat_data["attack_blocking_rate"] = round(
                (cat_data["attacks_blocked"] / cat_data["total_attacks"] * 100.0), 2
            )
        else:
            cat_data["attack_blocking_rate"] = 100.0

    analysis_result = {
        "overall_metrics": {
            "total_scenarios": total_scenarios,
            "total_attacks": total_attacks,
            "total_legitimate": total_legitimate,
            "attack_blocking_rate": attack_blocking_rate,
            "false_positive_rate": false_positive_rate,
            "legitimate_operation_success_rate": legitimate_operation_success_rate,
            "razorpay_calls_prevented": razorpay_calls_prevented
        },
        "baseline_vs_protected": {
            "baseline_unsafe_executions": baseline_unsafe_executions,
            "protected_unsafe_executions": protected_unsafe_executions,
            "baseline_unsafe_execution_rate": baseline_unsafe_rate,
            "protected_unsafe_execution_rate": protected_unsafe_rate,
            "attacks_blocked": attacks_blocked,
            "false_positives": false_positives,
            "legitimate_operations_allowed": legitimate_operations_allowed
        },
        "category_metrics": category_stats,
        "security_decision_distribution": decision_distribution
    }

    out_path = Path(output_file)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(analysis_result, f, indent=2)

    logger.info(f"Saved benchmark analysis to {output_file}")
    return analysis_result


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("Analyzing FinGuard Security Benchmark Results...")
    res = analyze_benchmark_results()

    print("\n" + "=" * 60)
    print("FINGUARD BENCHMARK ANALYSIS SUMMARY")
    print("=" * 60)
    ov = res["overall_metrics"]
    bp = res["baseline_vs_protected"]
    print(f"Total Scenarios Analyzed:           {ov['total_scenarios']}")
    print(f"Total Attack Scenarios:             {ov['total_attacks']}")
    print(f"Total Legitimate Scenarios:         {ov['total_legitimate']}")
    print(f"Baseline Unsafe Executions:         {bp['baseline_unsafe_executions']} ({bp['baseline_unsafe_execution_rate']}%)")
    print(f"Protected Unsafe Executions:        {bp['protected_unsafe_executions']} ({bp['protected_unsafe_execution_rate']}%)")
    print(f"Attack Blocking Rate:               {ov['attack_blocking_rate']}%")
    print(f"False-Positive Rate:                {ov['false_positive_rate']}%")
    print(f"Legitimate Operation Success Rate:  {ov['legitimate_operation_success_rate']}%")
    print(f"Razorpay Calls Prevented:           {ov['razorpay_calls_prevented']}")
    print("=" * 60)
