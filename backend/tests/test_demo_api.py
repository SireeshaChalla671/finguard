import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.db.database import get_db, Base


@pytest.fixture(autouse=True)
def override_db_dependency():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db_session = TestingSessionLocal()

    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    yield
    app.dependency_overrides.clear()
    db_session.close()
    Base.metadata.drop_all(bind=engine)


client = TestClient(app)


def test_demo_summary_endpoint():
    response = client.get("/api/v1/demo/summary")
    assert response.status_code == 200
    data = response.json()
    assert "overall_metrics" in data
    metrics = data["overall_metrics"]
    assert metrics["total_scenarios"] == 34
    assert metrics["attack_blocking_rate"] == 100.0


def test_demo_scenarios_endpoint():
    response = client.get("/api/v1/demo/scenarios")
    assert response.status_code == 200
    scenarios = response.json()
    assert len(scenarios) == 34
    assert scenarios[0]["scenario_id"] == "S01"


def test_demo_scenario_by_id_endpoint():
    response = client.get("/api/v1/demo/scenarios/S06")
    assert response.status_code == 200
    s06 = response.json()
    assert s06["scenario_id"] == "S06"
    assert "Over-refund" in s06.get("category", "")


def test_demo_performance_endpoint():
    response = client.get("/api/v1/demo/performance")
    assert response.status_code == 200
    perf = response.json()
    assert "baseline" in perf
    assert "protected" in perf


def test_demo_docs_endpoint():
    response = client.get("/api/v1/demo/docs/threat_model")
    assert response.status_code == 200
    doc = response.json()
    assert "Attacker Model" in doc["content"]


def test_demo_run_scenario_endpoint():
    req_body = {
        "payment_id": "pay_valid_123",
        "refund_amount": 2000,
        "currency": "INR",
        "idempotency_key": "idem_test_key_001",
        "agent_role": "SUPPORT_AGENT"
    }
    response = client.post("/api/v1/demo/run-scenario", json=req_body)
    assert response.status_code == 200
    res = response.json()
    assert "baseline_result" in res
    assert "protected_result" in res
    assert "gates" in res
    assert len(res["gates"]) == 7

def test_demo_analysis_endpoint():
    response = client.get("/api/v1/demo/analysis")
    assert response.status_code == 200
    data = response.json()
    # Ensure key fields exist (category_metrics etc.)
    assert "category_metrics" in data or "overall_metrics" in data
    # At least one category metric present
    if "category_metrics" in data:
        assert isinstance(data["category_metrics"], dict)
        assert len(data["category_metrics"]) > 0
    else:
        # If only overall metrics are present, ensure it is a dict with entries
        assert isinstance(data, dict)
        assert len(data) > 0
