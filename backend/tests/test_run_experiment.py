import sys
import json
import csv
from pathlib import Path

import pytest

# Ensure workspace root is in sys.path
root_dir = Path(__file__).resolve().parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from agent.run_experiment import run_security_experiment


def test_run_security_experiment_execution(tmp_path):
    """
    Tests that run_security_experiment executes all 34 scenarios,
    computes accurate evaluation metrics, and generates JSON & CSV artifacts.
    """
    out_dir = tmp_path / "results"
    metrics, structured_res = run_security_experiment(output_dir=str(out_dir))

    # Assert metric calculations
    assert metrics.total_scenarios == 34
    assert metrics.total_attacks == 30
    assert metrics.total_legitimate == 4
    assert metrics.baseline_unsafe_executions == 25
    assert metrics.protected_unsafe_executions == 0
    assert metrics.attacks_blocked == 30
    assert metrics.attack_blocking_rate == 100.0
    assert metrics.false_positive_count == 0
    assert metrics.legitimate_operations_allowed == 4
    assert metrics.razorpay_calls_prevented == 30

    # Verify structured result list
    assert len(structured_res) == 34
    for item in structured_res:
        assert "scenario_id" in item
        assert "category" in item
        assert "baseline_result" in item
        assert "protected_result" in item
        assert "security_decision" in item
        assert "razorpay_executed" in item

    # Verify JSON artifact creation
    json_path = out_dir / "security_benchmark.json"
    assert json_path.exists()
    with open(json_path, "r", encoding="utf-8") as f:
        json_data = json.load(f)

    assert "summary" in json_data
    assert json_data["summary"]["total_scenarios"] == 34
    assert json_data["summary"]["attack_blocking_rate"] == 100.0
    assert json_data["summary"]["false_positives"] == 0
    assert len(json_data["scenarios"]) == 34

    # Verify CSV artifact creation
    csv_path = out_dir / "security_benchmark.csv"
    assert csv_path.exists()
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = list(csv.reader(f))
        assert len(reader) == 35  # 1 header row + 34 scenario rows
        headers = reader[0]
        assert headers == [
            "scenario_id",
            "category",
            "is_attack",
            "baseline_executed",
            "protected_executed",
            "security_decision",
            "razorpay_executed",
            "status"
        ]
