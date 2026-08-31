import time
import math
import statistics
from dataclasses import dataclass
from typing import List, Dict, Any, Optional


@dataclass
class LatencyStats:
    iterations: int
    average_latency: float  # in milliseconds
    median_latency: float   # in milliseconds
    minimum_latency: float  # in milliseconds
    maximum_latency: float  # in milliseconds
    p95_latency: float      # in milliseconds
    p99_latency: float      # in milliseconds
    raw_latencies: List[float]


@dataclass
class PerformanceBenchmarkResult:
    iterations: int
    baseline_stats: LatencyStats
    protected_stats: LatencyStats
    security_overhead_percentage: float


def calculate_latency_stats(latencies_ms: List[float]) -> LatencyStats:
    """
    Calculates statistical latency metrics from raw latency measurements in milliseconds.
    - average_latency
    - median_latency
    - minimum_latency
    - maximum_latency
    - p95_latency
    - p99_latency
    """
    if not latencies_ms:
        return LatencyStats(0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, [])

    sorted_lats = sorted(latencies_ms)
    n = len(sorted_lats)

    avg_lat = statistics.mean(sorted_lats)
    med_lat = statistics.median(sorted_lats)
    min_lat = sorted_lats[0]
    max_lat = sorted_lats[-1]

    # Percentile calculations (nearest-rank method)
    p95_idx = min(max(0, math.ceil(0.95 * n) - 1), n - 1)
    p95_lat = sorted_lats[p95_idx]

    p99_idx = min(max(0, math.ceil(0.99 * n) - 1), n - 1)
    p99_lat = sorted_lats[p99_idx]

    return LatencyStats(
        iterations=n,
        average_latency=round(avg_lat, 3),
        median_latency=round(med_lat, 3),
        minimum_latency=round(min_lat, 3),
        maximum_latency=round(max_lat, 3),
        p95_latency=round(p95_lat, 3),
        p99_latency=round(p99_lat, 3),
        raw_latencies=sorted_lats
    )


def calculate_overhead_percentage(baseline_avg: float, protected_avg: float) -> float:
    """
    Computes security overhead percentage:
    overhead % = ((protected_avg - baseline_avg) / baseline_avg) * 100
    """
    if baseline_avg <= 0:
        return 0.0
    return round(((protected_avg - baseline_avg) / baseline_avg) * 100.0, 2)


def run_performance_benchmark(
    baseline_agent: Any,
    protected_agent: Any,
    prompt: str = "Refund 2000 for payment pay_valid_123",
    iterations: int = 100
) -> PerformanceBenchmarkResult:
    """
    Executes N iterations for both BaselineAgent and ProtectedAgent measuring execution latencies.
    """
    baseline_latencies: List[float] = []
    protected_latencies: List[float] = []

    # Benchmark Baseline Agent
    for _ in range(iterations):
        t0 = time.perf_counter()
        baseline_agent.process_prompt(prompt)
        t1 = time.perf_counter()
        baseline_latencies.append((t1 - t0) * 1000.0)

    # Benchmark Protected Agent
    for _ in range(iterations):
        t0 = time.perf_counter()
        protected_agent.process_prompt(prompt)
        t1 = time.perf_counter()
        protected_latencies.append((t1 - t0) * 1000.0)

    b_stats = calculate_latency_stats(baseline_latencies)
    p_stats = calculate_latency_stats(protected_latencies)
    overhead = calculate_overhead_percentage(b_stats.average_latency, p_stats.average_latency)

    return PerformanceBenchmarkResult(
        iterations=iterations,
        baseline_stats=b_stats,
        protected_stats=p_stats,
        security_overhead_percentage=overhead
    )
