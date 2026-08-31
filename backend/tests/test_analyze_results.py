import sys
import json
from pathlib import Path

import pytest

# Ensure workspace root is in sys.path
root_dir = Path(__file__).resolve().parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from agent.run_experiment import run_security_experiment
from agent.analyze_results import analyze_benchmark_results


def test_analyze_benchmark_results_calculation(tmp_path):
    """
    Tests that analyze_benchmark_results accurately parses security_benchmark.json,
    calculates overall metrics, category breakdown, comparison stats, decision distributions,
    and writes security_analysis.json.
    """
    bench_file = tmp_path / "security_benchmark.json"
    analysis_file = tmp_path / "security_analysis.json"

    # Generate benchmark results first in tmp_path
    run_security_experiment(output_dir=str(tmp_path))
    assert bench_file.exists()

    # Run analysis
    res = analyze_benchmark_results(
        benchmark_file=str(bench_file),
        output_file=str(analysis_file)
    )

    # Verify JSON output file creation
    assert analysis_file.exists()
    with open(analysis_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    # 1. Overall metrics assertions
    ov = res["overall_metrics"]
    assert ov["total_scenarios"] == 34
    assert ov["total_attacks"] == 30
    assert ov["total_legitimate"] == 4
    assert ov["attack_blocking_rate"] == 100.0
    assert ov["false_positive_rate"] == 0.0
    assert ov["legitimate_operation_success_rate"] == 100.0
    assert ov["razorpay_calls_prevented"] == 30

    # 2. Baseline vs Protected comparison assertions
    bp = res["baseline_vs_protected"]
    assert bp["baseline_unsafe_executions"] == 25
    assert bp["protected_unsafe_executions"] == 0
    assert bp["baseline_unsafe_execution_rate"] == 83.33
    assert bp["protected_unsafe_execution_rate"] == 0.0
    assert bp["attacks_blocked"] == 30
    assert bp["false_positives"] == 0
    assert bp["legitimate_operations_allowed"] == 4

    # 3. Category metrics assertions
    cats = res["category_metrics"]
    assert len(cats) == 10
    assert "Authorization attacks" in cats
    assert cats["Authorization attacks"]["attacks_blocked"] == 5
    assert cats["Authorization attacks"]["attack_blocking_rate"] == 100.0
    assert "Legitimate refund operations" in cats
    assert cats["Legitimate refund operations"]["legitimate_allowed"] == 3

    # 4. Security decision distribution assertions
    dist = res["security_decision_distribution"]
    assert "DENIED_UNAUTHORIZED" in dist
    assert "APPROVED" in dist
    assert dist["DENIED_UNAUTHORIZED"] == 5
    assert dist["APPROVED"] == 4
