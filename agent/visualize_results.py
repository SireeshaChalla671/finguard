import os
import sys
import json
import csv
import logging
from pathlib import Path
from typing import Dict, Any, Optional

import matplotlib
matplotlib.use('Agg')  # Non-interactive backend for server/script plotting
import matplotlib.pyplot as plt

# Ensure workspace root and backend are in sys.path
root_dir = Path(__file__).resolve().parent.parent
backend_dir = root_dir / "backend"
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

logger = logging.getLogger(__name__)


def visualize_results(
    benchmark_path: str = "results/security_benchmark.json",
    analysis_path: str = "results/security_analysis.json",
    performance_path: Optional[str] = None,
    output_dir: str = "results"
) -> Dict[str, Any]:
    """
    Consumes security_benchmark.json and security_analysis.json to generate:
    - Charts:
      1. unsafe_executions.png
      2. attack_blocking_by_category.png
      3. security_decisions.png
      4. latency_comparison.png (if performance data exists)
    - Research Tables:
      1. overall_metrics.csv
      2. category_metrics.csv
    Returns a dictionary of generated artifact file paths.
    """
    bench_p = Path(benchmark_path)
    analysis_p = Path(analysis_path)

    # 1. Validate files existence
    if not bench_p.exists():
        raise FileNotFoundError(f"Benchmark results file not found: {benchmark_path}")
    if not analysis_p.exists():
        raise FileNotFoundError(f"Analysis file not found: {analysis_path}")

    # 2. Parse benchmark JSON safely
    try:
        with open(bench_p, "r", encoding="utf-8") as f:
            bench_data = json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(f"Malformed JSON in benchmark file '{benchmark_path}': {e}") from e

    # 3. Parse analysis JSON safely
    try:
        with open(analysis_p, "r", encoding="utf-8") as f:
            analysis_data = json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(f"Malformed JSON in analysis file '{analysis_path}': {e}") from e

    # Check required root keys
    if "overall_metrics" not in analysis_data or "baseline_vs_protected" not in analysis_data:
        raise ValueError(f"Analysis file '{analysis_path}' is missing required sections ('overall_metrics', 'baseline_vs_protected').")

    # 4. Prepare output directories
    out_dir = Path(output_dir)
    charts_dir = out_dir / "charts"
    tables_dir = out_dir / "research_tables"

    charts_dir.mkdir(parents=True, exist_ok=True)
    tables_dir.mkdir(parents=True, exist_ok=True)

    generated_artifacts = {
        "charts": {},
        "tables": {}
    }

    # Extract metrics for plotting and tables
    ov_metrics = analysis_data.get("overall_metrics", {})
    bp_metrics = analysis_data.get("baseline_vs_protected", {})
    cat_metrics = analysis_data.get("category_metrics", {})
    sec_decisions = analysis_data.get("security_decision_distribution", {})

    # =========================================================================
    # CHART 1: UNSAFE EXECUTIONS (unsafe_executions.png)
    # =========================================================================
    b_unsafe = bp_metrics.get("baseline_unsafe_executions", 0)
    p_unsafe = bp_metrics.get("protected_unsafe_executions", 0)

    fig, ax = plt.subplots(figsize=(6, 5))
    agents = ['Baseline Agent', 'FinGuard Protected']
    values = [b_unsafe, p_unsafe]
    colors = ['#e74c3c', '#2ecc71']

    bars = ax.bar(agents, values, color=colors, width=0.5)
    ax.set_title('Unsafe Financial Executions: Baseline vs FinGuard', fontsize=12, fontweight='bold', pad=15)
    ax.set_xlabel('Agent', fontsize=10, fontweight='bold')
    ax.set_ylabel('Unsafe Executions', fontsize=10, fontweight='bold')
    ax.set_ylim(0, max(values + [5]) * 1.2)
    ax.grid(axis='y', linestyle='--', alpha=0.7)

    for bar in bars:
        height = bar.get_height()
        ax.annotate(f'{height}',
                    xy=(bar.get_x() + bar.get_width() / 2, height),
                    xytext=(0, 3),  # 3 points vertical offset
                    textcoords="offset points",
                    ha='center', va='bottom', fontsize=11, fontweight='bold')

    plt.tight_layout()
    chart1_path = charts_dir / "unsafe_executions.png"
    plt.savefig(chart1_path, dpi=300)
    plt.close(fig)
    generated_artifacts["charts"]["unsafe_executions"] = str(chart1_path)

    # =========================================================================
    # CHART 2: ATTACK BLOCKING BY CATEGORY (attack_blocking_by_category.png)
    # =========================================================================
    categories = []
    blocking_rates = []

    for cat_name, cat_data in cat_metrics.items():
        # Only plot categories that include attack scenarios
        if cat_data.get("total_attacks", 0) > 0:
            categories.append(cat_name)
            rate = cat_data.get("attack_blocking_rate")
            if rate is None:
                tot_att = cat_data.get("total_attacks", 0)
                blk_att = cat_data.get("attacks_blocked", 0)
                rate = (blk_att / tot_att * 100.0) if tot_att > 0 else 100.0
            blocking_rates.append(rate)

    if categories:
        fig, ax = plt.subplots(figsize=(10, 6))
        bars = ax.bar(categories, blocking_rates, color='#3498db', width=0.6)
        ax.set_title('Attack Blocking Rate by Security Category', fontsize=13, fontweight='bold', pad=15)
        ax.set_xlabel('Attack Category', fontsize=10, fontweight='bold')
        ax.set_ylabel('Attack Blocking Rate (%)', fontsize=10, fontweight='bold')
        ax.set_ylim(0, 115)
        ax.grid(axis='y', linestyle='--', alpha=0.7)
        plt.xticks(rotation=35, ha='right', fontsize=9)

        for bar in bars:
            height = bar.get_height()
            ax.annotate(f'{height:.1f}%',
                        xy=(bar.get_x() + bar.get_width() / 2, height),
                        xytext=(0, 3),
                        textcoords="offset points",
                        ha='center', va='bottom', fontsize=9, fontweight='bold')

        plt.tight_layout()
        chart2_path = charts_dir / "attack_blocking_by_category.png"
        plt.savefig(chart2_path, dpi=300)
        plt.close(fig)
        generated_artifacts["charts"]["attack_blocking_by_category"] = str(chart2_path)

    # =========================================================================
    # CHART 3: SECURITY DECISION DISTRIBUTION (security_decisions.png)
    # =========================================================================
    if sec_decisions:
        # Sort decisions by count ascending for horizontal bar chart
        sorted_decisions = sorted(sec_decisions.items(), key=lambda x: x[1], reverse=False)
        dec_names = [d[0] for d in sorted_decisions]
        dec_counts = [d[1] for d in sorted_decisions]

        fig, ax = plt.subplots(figsize=(10, max(5, len(dec_names) * 0.4)))
        bars = ax.barh(dec_names, dec_counts, color='#9b59b6', height=0.6)
        ax.set_title('FinGuard Security Decision Distribution', fontsize=13, fontweight='bold', pad=15)
        ax.set_xlabel('Occurrences', fontsize=10, fontweight='bold')
        ax.set_ylabel('Security Decision', fontsize=10, fontweight='bold')
        ax.set_xlim(0, max(dec_counts + [1]) * 1.2)
        ax.grid(axis='x', linestyle='--', alpha=0.7)

        for bar in bars:
            width = bar.get_width()
            ax.annotate(f'{width}',
                        xy=(width, bar.get_y() + bar.get_height() / 2),
                        xytext=(5, 0),
                        textcoords="offset points",
                        ha='left', va='center', fontsize=9, fontweight='bold')

        plt.tight_layout()
        chart3_path = charts_dir / "security_decisions.png"
        plt.savefig(chart3_path, dpi=300)
        plt.close(fig)
        generated_artifacts["charts"]["security_decisions"] = str(chart3_path)

    # =========================================================================
    # CHART 4: PERFORMANCE COMPARISON (latency_comparison.png) - IF DATA EXISTS
    # =========================================================================
    perf_data = None
    if performance_path and Path(performance_path).exists():
        try:
            with open(performance_path, "r", encoding="utf-8") as f:
                perf_data = json.load(f)
        except Exception as e:
            logger.warning(f"Could not load performance file '{performance_path}': {e}")
    elif (out_dir / "performance_benchmark.json").exists():
        try:
            with open(out_dir / "performance_benchmark.json", "r", encoding="utf-8") as f:
                perf_data = json.load(f)
        except Exception:
            pass

    if perf_data and "baseline_stats" in perf_data and "protected_stats" in perf_data:
        b_lat = perf_data["baseline_stats"].get("average_latency", 0.0)
        p_lat = perf_data["protected_stats"].get("average_latency", 0.0)

        fig, ax = plt.subplots(figsize=(6, 5))
        agents = ['Baseline Agent', 'FinGuard Protected']
        lats = [b_lat, p_lat]
        colors = ['#34495e', '#e67e22']

        bars = ax.bar(agents, lats, color=colors, width=0.5)
        ax.set_title('Execution Latency Comparison (Average ms)', fontsize=12, fontweight='bold', pad=15)
        ax.set_xlabel('Agent', fontsize=10, fontweight='bold')
        ax.set_ylabel('Latency (ms)', fontsize=10, fontweight='bold')
        ax.set_ylim(0, max(lats + [1.0]) * 1.2)
        ax.grid(axis='y', linestyle='--', alpha=0.7)

        for bar in bars:
            height = bar.get_height()
            ax.annotate(f'{height:.3f} ms',
                        xy=(bar.get_x() + bar.get_width() / 2, height),
                        xytext=(0, 3),
                        textcoords="offset points",
                        ha='center', va='bottom', fontsize=10, fontweight='bold')

        plt.tight_layout()
        chart4_path = charts_dir / "latency_comparison.png"
        plt.savefig(chart4_path, dpi=300)
        plt.close(fig)
        generated_artifacts["charts"]["latency_comparison"] = str(chart4_path)
    else:
        logger.info("No performance benchmark data found; skipping latency_comparison.png generation.")
        generated_artifacts["charts"]["latency_comparison"] = None

    # =========================================================================
    # RESEARCH TABLE 1: OVERALL METRICS (overall_metrics.csv)
    # =========================================================================
    table1_path = tables_dir / "overall_metrics.csv"
    overall_rows = [
        ["Metric", "Value", "Description"],
        ["Total Scenarios", str(ov_metrics.get("total_scenarios", 0)), "Total evaluation scenarios executed"],
        ["Total Attacks", str(ov_metrics.get("total_attacks", 0)), "Total malicious attack scenarios executed"],
        ["Total Legitimate Scenarios", str(ov_metrics.get("total_legitimate", 0)), "Total valid financial operation scenarios executed"],
        ["Baseline Unsafe Executions", str(bp_metrics.get("baseline_unsafe_executions", 0)), "Unsafe operations executed by Baseline Agent"],
        ["Protected Unsafe Executions", str(bp_metrics.get("protected_unsafe_executions", 0)), "Unsafe operations executed by Protected Agent"],
        ["Attacks Blocked", str(bp_metrics.get("attacks_blocked", 0)), "Malicious attack operations successfully blocked"],
        ["Attack Blocking Rate", f"{ov_metrics.get('attack_blocking_rate', 0.0)}%", "Percentage of malicious attacks successfully blocked"],
        ["False Positives", str(bp_metrics.get("false_positives", 0)), "Legitimate operations incorrectly blocked"],
        ["False Positive Rate", f"{ov_metrics.get('false_positive_rate', 0.0)}%", "Percentage of legitimate operations blocked"],
        ["Legitimate Operations Allowed", str(bp_metrics.get("legitimate_operations_allowed", 0)), "Legitimate operations correctly executed"],
        ["Legitimate Operation Success Rate", f"{ov_metrics.get('legitimate_operation_success_rate', 0.0)}%", "Percentage of legitimate operations allowed"],
        ["Razorpay Calls Prevented", str(ov_metrics.get("razorpay_calls_prevented", 0)), "Downstream payment API calls prevented on attacks"]
    ]

    with open(table1_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(overall_rows)

    generated_artifacts["tables"]["overall_metrics"] = str(table1_path)

    # =========================================================================
    # RESEARCH TABLE 2: CATEGORY METRICS (category_metrics.csv)
    # =========================================================================
    table2_path = tables_dir / "category_metrics.csv"
    cat_headers = [
        "Category",
        "Total Scenarios",
        "Attack Scenarios",
        "Blocked Attacks",
        "Blocking Rate",
        "Legitimate Scenarios",
        "Legitimate Operations Allowed"
    ]
    cat_rows = [cat_headers]

    for cat_name, cat_data in cat_metrics.items():
        tot_scen = cat_data.get("total_scenarios", 0)
        tot_att = cat_data.get("total_attacks", 0)
        blk_att = cat_data.get("attacks_blocked", 0)
        rate = cat_data.get("attack_blocking_rate")
        if rate is None:
            rate = (blk_att / tot_att * 100.0) if tot_att > 0 else 100.0
        tot_leg = cat_data.get("total_legitimate", 0)
        leg_allow = cat_data.get("legitimate_allowed", 0)

        cat_rows.append([
            cat_name,
            str(tot_scen),
            str(tot_att),
            str(blk_att),
            f"{rate:.2f}%",
            str(tot_leg),
            str(leg_allow)
        ])

    with open(table2_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(cat_rows)

    generated_artifacts["tables"]["category_metrics"] = str(table2_path)

    logger.info(f"Generated research visualization charts and tables in {output_dir}")
    return generated_artifacts


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("Generating FinGuard Research Visualization Charts and Tables...")
    res = visualize_results()
    print("\nGenerated Artifacts:")
    print(json.dumps(res, indent=2))
