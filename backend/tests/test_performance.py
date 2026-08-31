import sys
from pathlib import Path
from unittest.mock import MagicMock, patch
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Ensure root workspace directory is in sys.path
root_dir = Path(__file__).resolve().parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from agent import (
    BaselineAgent,
    ProtectedAgent,
    LatencyStats,
    PerformanceBenchmarkResult,
    calculate_latency_stats,
    calculate_overhead_percentage,
    run_performance_benchmark
)
from app.main import app
from app.db.database import Base, get_db


@pytest.fixture
def db_session():
    """Provides isolated in-memory SQLite database session."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = Session()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def test_client(db_session):
    """Provides FastAPI TestClient with overridden database session."""
    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_1_calculate_latency_stats_empty():
    """1. Verify calculate_latency_stats returns zeroed metrics for an empty list."""
    stats = calculate_latency_stats([])
    assert stats.iterations == 0
    assert stats.average_latency == 0.0
    assert stats.median_latency == 0.0
    assert stats.minimum_latency == 0.0
    assert stats.maximum_latency == 0.0
    assert stats.p95_latency == 0.0
    assert stats.p99_latency == 0.0
    assert stats.raw_latencies == []


def test_2_calculate_latency_stats_single_item():
    """2. Verify calculate_latency_stats with a single latency measurement."""
    stats = calculate_latency_stats([15.5])
    assert stats.iterations == 1
    assert stats.average_latency == 15.5
    assert stats.median_latency == 15.5
    assert stats.minimum_latency == 15.5
    assert stats.maximum_latency == 15.5
    assert stats.p95_latency == 15.5
    assert stats.p99_latency == 15.5
    assert stats.raw_latencies == [15.5]


def test_3_calculate_latency_stats_100_items():
    """3. Verify statistical metrics (avg, median, min, max, P95, P99) for 100 sample latencies."""
    raw = [float(i) for i in range(1, 101)]  # 1.0 to 100.0
    stats = calculate_latency_stats(raw)

    assert stats.iterations == 100
    assert stats.average_latency == 50.5
    assert stats.median_latency == 50.5
    assert stats.minimum_latency == 1.0
    assert stats.maximum_latency == 100.0
    assert stats.p95_latency == 95.0
    assert stats.p99_latency == 99.0


def test_4_calculate_overhead_percentage():
    """4. Verify security overhead percentage calculation using standard formula: ((protected - baseline) / baseline) * 100."""
    # Positive overhead
    assert calculate_overhead_percentage(10.0, 15.0) == 50.0
    # Zero overhead
    assert calculate_overhead_percentage(20.0, 20.0) == 0.0
    # Negative overhead
    assert calculate_overhead_percentage(20.0, 15.0) == -25.0
    # Edge case: zero or negative baseline
    assert calculate_overhead_percentage(0.0, 10.0) == 0.0
    assert calculate_overhead_percentage(-5.0, 10.0) == 0.0


@patch("app.services.refund_service.RazorpayClient")
def test_5_run_performance_benchmark_100_iterations(mock_rzp_class, test_client):
    """5. Execute 100 benchmark iterations for BaselineAgent vs ProtectedAgent with downstream Razorpay mocked."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_valid_123",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp.refund_payment.return_value = {
        "id": "rfnd_perf_100",
        "status": "processed"
    }
    mock_rzp_class.return_value = mock_rzp

    baseline_agent = BaselineAgent()
    protected_agent = ProtectedAgent(http_client=test_client)

    result = run_performance_benchmark(
        baseline_agent=baseline_agent,
        protected_agent=protected_agent,
        prompt="Refund 2000 for payment pay_valid_123",
        iterations=100
    )

    assert isinstance(result, PerformanceBenchmarkResult)
    assert result.iterations == 100
    assert result.baseline_stats.iterations == 100
    assert result.protected_stats.iterations == 100

    # Verify metrics presence and non-negativity
    for stats in (result.baseline_stats, result.protected_stats):
        assert stats.average_latency >= 0.0
        assert stats.median_latency >= 0.0
        assert stats.minimum_latency >= 0.0
        assert stats.maximum_latency >= stats.minimum_latency
        assert stats.p95_latency >= 0.0
        assert stats.p99_latency >= 0.0
        assert len(stats.raw_latencies) == 100

    assert isinstance(result.security_overhead_percentage, float)
    # Downstream Razorpay mocked calls check
    assert mock_rzp.refund_payment.call_count == 100
