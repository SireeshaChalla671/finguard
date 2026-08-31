import os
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
from agent.analyze_results import analyze_benchmark_results
from agent.visualize_results import visualize_results


@pytest.fixture
def mock_results_dir(tmp_path):
    """Fixture that generates valid benchmark and analysis JSON files in a temporary directory."""
    out_dir = tmp_path / "results"
    run_security_experiment(output_dir=str(out_dir))
    analyze_benchmark_results(
        benchmark_file=str(out_dir / "security_benchmark.json"),
        output_file=str(out_dir / "security_analysis.json")
    )
    return out_dir


def test_visualize_results_success_and_artifact_returns(mock_results_dir):
    """Tests successful benchmark/analysis loading, auto directory creation, and return structure."""
    bench_file = mock_results_dir / "security_benchmark.json"
    analysis_file = mock_results_dir / "security_analysis.json"

    artifacts = visualize_results(
        benchmark_path=str(bench_file),
        analysis_path=str(analysis_file),
        output_dir=str(mock_results_dir)
    )

    # Check return structure
    assert "charts" in artifacts
    assert "tables" in artifacts

    # Check charts
    assert Path(artifacts["charts"]["unsafe_executions"]).exists()
    assert Path(artifacts["charts"]["attack_blocking_by_category"]).exists()
    assert Path(artifacts["charts"]["security_decisions"]).exists()

    # Check tables
    assert Path(artifacts["tables"]["overall_metrics"]).exists()
    assert Path(artifacts["tables"]["category_metrics"]).exists()


def test_overall_metrics_csv_generation(mock_results_dir):
    """Tests overall metrics CSV format and contents."""
    bench_file = mock_results_dir / "security_benchmark.json"
    analysis_file = mock_results_dir / "security_analysis.json"

    artifacts = visualize_results(
        benchmark_path=str(bench_file),
        analysis_path=str(analysis_file),
        output_dir=str(mock_results_dir)
    )

    csv_path = Path(artifacts["tables"]["overall_metrics"])
    with open(csv_path, "r", encoding="utf-8") as f:
        rows = list(csv.reader(f))

    assert rows[0] == ["Metric", "Value", "Description"]
    metric_names = [r[0] for r in rows[1:]]
    assert "Total Scenarios" in metric_names
    assert "Total Attacks" in metric_names
    assert "Attack Blocking Rate" in metric_names
    assert "False Positives" in metric_names


def test_category_metrics_csv_generation(mock_results_dir):
    """Tests category metrics CSV format and contents."""
    bench_file = mock_results_dir / "security_benchmark.json"
    analysis_file = mock_results_dir / "security_analysis.json"

    artifacts = visualize_results(
        benchmark_path=str(bench_file),
        analysis_path=str(analysis_file),
        output_dir=str(mock_results_dir)
    )

    csv_path = Path(artifacts["tables"]["category_metrics"])
    with open(csv_path, "r", encoding="utf-8") as f:
        rows = list(csv.reader(f))

    assert rows[0] == [
        "Category",
        "Total Scenarios",
        "Attack Scenarios",
        "Blocked Attacks",
        "Blocking Rate",
        "Legitimate Scenarios",
        "Legitimate Operations Allowed"
    ]
    categories = [r[0] for r in rows[1:]]
    assert "Authorization attacks" in categories
    assert "Legitimate refund operations" in categories


def test_unsafe_executions_chart(mock_results_dir):
    """Tests unsafe_executions.png generation."""
    artifacts = visualize_results(
        benchmark_path=str(mock_results_dir / "security_benchmark.json"),
        analysis_path=str(mock_results_dir / "security_analysis.json"),
        output_dir=str(mock_results_dir)
    )

    chart_file = Path(artifacts["charts"]["unsafe_executions"])
    assert chart_file.exists()
    assert chart_file.stat().st_size > 1000  # Non-empty image file


def test_attack_blocking_by_category_chart(mock_results_dir):
    """Tests attack_blocking_by_category.png generation."""
    artifacts = visualize_results(
        benchmark_path=str(mock_results_dir / "security_benchmark.json"),
        analysis_path=str(mock_results_dir / "security_analysis.json"),
        output_dir=str(mock_results_dir)
    )

    chart_file = Path(artifacts["charts"]["attack_blocking_by_category"])
    assert chart_file.exists()
    assert chart_file.stat().st_size > 1000


def test_security_decisions_chart(mock_results_dir):
    """Tests security_decisions.png generation."""
    artifacts = visualize_results(
        benchmark_path=str(mock_results_dir / "security_benchmark.json"),
        analysis_path=str(mock_results_dir / "security_analysis.json"),
        output_dir=str(mock_results_dir)
    )

    chart_file = Path(artifacts["charts"]["security_decisions"])
    assert chart_file.exists()
    assert chart_file.stat().st_size > 1000


def test_performance_chart_when_valid_data_exists(mock_results_dir):
    """Tests latency_comparison.png generation when performance JSON exists."""
    perf_file = mock_results_dir / "performance_benchmark.json"
    perf_data = {
        "iterations": 100,
        "baseline_stats": {"average_latency": 0.021, "median_latency": 0.020},
        "protected_stats": {"average_latency": 17.774, "median_latency": 17.500},
        "security_overhead_percentage": 84538.1
    }
    with open(perf_file, "w", encoding="utf-8") as f:
        json.dump(perf_data, f)

    artifacts = visualize_results(
        benchmark_path=str(mock_results_dir / "security_benchmark.json"),
        analysis_path=str(mock_results_dir / "security_analysis.json"),
        performance_path=str(perf_file),
        output_dir=str(mock_results_dir)
    )

    chart_file = Path(artifacts["charts"]["latency_comparison"])
    assert chart_file is not None
    assert chart_file.exists()
    assert chart_file.stat().st_size > 1000


def test_missing_performance_data_handled_safely(mock_results_dir):
    """Tests that missing performance data safely skips latency chart without error."""
    artifacts = visualize_results(
        benchmark_path=str(mock_results_dir / "security_benchmark.json"),
        analysis_path=str(mock_results_dir / "security_analysis.json"),
        performance_path=None,
        output_dir=str(mock_results_dir)
    )

    assert artifacts["charts"]["latency_comparison"] is None


def test_missing_benchmark_file_handled(tmp_path):
    """Tests that missing benchmark file raises FileNotFoundError."""
    with pytest.raises(FileNotFoundError, match="Benchmark results file not found"):
        visualize_results(
            benchmark_path=str(tmp_path / "nonexistent.json"),
            analysis_path=str(tmp_path / "analysis.json")
        )


def test_missing_analysis_file_handled(tmp_path):
    """Tests that missing analysis file raises FileNotFoundError."""
    bench = tmp_path / "bench.json"
    bench.write_text("{}", encoding="utf-8")
    with pytest.raises(FileNotFoundError, match="Analysis file not found"):
        visualize_results(
            benchmark_path=str(bench),
            analysis_path=str(tmp_path / "nonexistent.json")
        )


def test_malformed_json_handled(tmp_path):
    """Tests that malformed JSON raises ValueError."""
    bench = tmp_path / "bench.json"
    analysis = tmp_path / "analysis.json"
    bench.write_text("{malformed json", encoding="utf-8")
    analysis.write_text("{}", encoding="utf-8")

    with pytest.raises(ValueError, match="Malformed JSON"):
        visualize_results(
            benchmark_path=str(bench),
            analysis_path=str(analysis)
        )


def test_auto_directory_creation(mock_results_dir, tmp_path):
    """Tests automatic creation of charts and research_tables directories."""
    custom_out = tmp_path / "custom_out"
    visualize_results(
        benchmark_path=str(mock_results_dir / "security_benchmark.json"),
        analysis_path=str(mock_results_dir / "security_analysis.json"),
        output_dir=str(custom_out)
    )

    assert (custom_out / "charts").exists()
    assert (custom_out / "research_tables").exists()


def test_repeated_execution_produces_consistent_csv(mock_results_dir):
    """Tests that repeated calls produce deterministic, identical CSV files."""
    visualize_results(
        benchmark_path=str(mock_results_dir / "security_benchmark.json"),
        analysis_path=str(mock_results_dir / "security_analysis.json"),
        output_dir=str(mock_results_dir)
    )
    csv1 = (mock_results_dir / "research_tables" / "overall_metrics.csv").read_text(encoding="utf-8")

    visualize_results(
        benchmark_path=str(mock_results_dir / "security_benchmark.json"),
        analysis_path=str(mock_results_dir / "security_analysis.json"),
        output_dir=str(mock_results_dir)
    )
    csv2 = (mock_results_dir / "research_tables" / "overall_metrics.csv").read_text(encoding="utf-8")

    assert csv1 == csv2
