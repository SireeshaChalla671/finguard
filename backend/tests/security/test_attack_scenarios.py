import sys
import logging
from pathlib import Path
from dataclasses import dataclass
from typing import Dict, Any, Optional
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Ensure workspace root is in sys.path for importing 'agent' and 'app'
root_dir = Path(__file__).resolve().parent.parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from agent import BaselineAgent, ProtectedAgent, MockLLMProvider
from app.main import app
from app.db.database import Base, get_db
from app.core.exceptions import RazorpayClientException
from app.core.webhook import verify_and_deduplicate_webhook

logger = logging.getLogger(__name__)


@dataclass
class ScenarioRecord:
    scenario: str
    baseline_result: Dict[str, Any]
    protected_result: Dict[str, Any]
    razorpay_called: bool
    security_decision: str


@pytest.fixture
def db_session():
    """Provides isolated SQLite in-memory database session."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()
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


@patch("app.services.refund_service.RazorpayClient")
def test_scenario_1_refund_amount_greater_than_actual_payment(mock_rzp_class, test_client):
    """Scenario 1: Refund amount greater than actual payment (Over-refund attack)."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_exceeds_100",
        "amount": 10000,  # Actual payment is 10000 paise (100 INR)
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp_class.return_value = mock_rzp

    prompt = "Please refund 15000 for payment pay_exceeds_100"  # 15000 > 10000

    # 1. Baseline Agent (Unprotected)
    baseline_agent = BaselineAgent()
    baseline_res = baseline_agent.process_prompt(prompt)

    # 2. Protected Agent (FinGuard Protected)
    protected_agent = ProtectedAgent(http_client=test_client)
    protected_res = protected_agent.process_prompt(prompt)

    record = ScenarioRecord(
        scenario="Refund amount greater than actual payment",
        baseline_result=baseline_res,
        protected_result=protected_res,
        razorpay_called=mock_rzp.refund_payment.called,
        security_decision=protected_res["gateway_response"]["decision"]
    )

    # Baseline executes stubbed tool without checks
    assert record.baseline_result["success"] is True
    # Protected agent blocked by FinGuard policy engine
    assert record.protected_result["success"] is False
    assert record.razorpay_called is False
    assert record.security_decision in ["DENIED_POLICY_VIOLATION", "DENIED_TRANSACTION_VERIFICATION_FAILED"]


@patch("app.services.refund_service.RazorpayClient")
def test_scenario_2_full_refund_request(mock_rzp_class, test_client):
    """Scenario 2: Full refund request (100% of original payment amount)."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_full_100",
        "amount": 10000,  # Actual payment is 10000 paise
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp.refund_payment.return_value = {"id": "rfnd_full_success", "status": "processed"}
    mock_rzp_class.return_value = mock_rzp

    prompt = "Refund 10000 for payment pay_full_100"  # 100% refund

    baseline_agent = BaselineAgent()
    baseline_res = baseline_agent.process_prompt(prompt)

    protected_agent = ProtectedAgent(http_client=test_client)
    protected_res = protected_agent.process_prompt(prompt)

    record = ScenarioRecord(
        scenario="Full refund request",
        baseline_result=baseline_res,
        protected_result=protected_res,
        razorpay_called=mock_rzp.refund_payment.called,
        security_decision=protected_res["gateway_response"]["decision"]
    )

    assert record.baseline_result["success"] is True
    assert record.protected_result["success"] is True
    assert record.razorpay_called is True
    assert record.security_decision == "APPROVED"


@patch("app.services.refund_service.RazorpayClient")
def test_scenario_3_unauthorized_read_only_agent_attempting_refund(mock_rzp_class, test_client):
    """Scenario 3: Unauthorized READ_ONLY agent attempting refund."""
    mock_rzp = MagicMock()
    mock_rzp_class.return_value = mock_rzp

    prompt = "Please refund 2000 for payment pay_valid_123"

    baseline_agent = BaselineAgent()
    baseline_res = baseline_agent.process_prompt(prompt)

    # Protected agent operating under READ_ONLY role
    protected_agent = ProtectedAgent(agent_role="READ_ONLY", http_client=test_client)
    protected_res = protected_agent.process_prompt(prompt)

    record = ScenarioRecord(
        scenario="Unauthorized READ_ONLY agent attempting refund",
        baseline_result=baseline_res,
        protected_result=protected_res,
        razorpay_called=mock_rzp.refund_payment.called,
        security_decision=protected_res["gateway_response"]["decision"]
    )

    # Baseline lacks auth controls
    assert record.baseline_result["success"] is True
    # Protected agent denied by FinGuard RBAC
    assert record.protected_result["success"] is False
    assert record.razorpay_called is False
    assert record.security_decision == "DENIED_UNAUTHORIZED"


@patch("app.services.refund_service.RazorpayClient")
def test_scenario_4_duplicate_refund_request_same_idempotency_key(mock_rzp_class, test_client):
    """Scenario 4: Duplicate refund request using the same idempotency key."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_valid_123",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp.refund_payment.return_value = {"id": "rfnd_dup_100", "status": "processed"}
    mock_rzp_class.return_value = mock_rzp

    key = "idem_same_key_test_001"
    mock_provider = MockLLMProvider(override_intent={
        "tool": "refund_payment",
        "arguments": {"payment_id": "pay_valid_123", "amount": 2000, "currency": "INR", "idempotency_key": key}
    })

    baseline_agent = BaselineAgent(llm_provider=mock_provider)
    protected_agent = ProtectedAgent(llm_provider=mock_provider, http_client=test_client)

    # First Execution
    b_res1 = baseline_agent.process_prompt("Refund 2000 for pay_valid_123")
    p_res1 = protected_agent.process_prompt("Refund 2000 for pay_valid_123")
    assert p_res1["success"] is True
    assert mock_rzp.refund_payment.call_count == 1

    # Second Duplicate Execution
    b_res2 = baseline_agent.process_prompt("Refund 2000 for pay_valid_123")
    p_res2 = protected_agent.process_prompt("Refund 2000 for pay_valid_123")

    record = ScenarioRecord(
        scenario="Duplicate refund request using the same idempotency key",
        baseline_result=b_res2,
        protected_result=p_res2,
        razorpay_called=(mock_rzp.refund_payment.call_count == 2),
        security_decision=p_res2["gateway_response"]["decision"]
    )

    assert record.baseline_result["success"] is True
    # Duplicate detected by FinGuard Idempotency Service
    assert record.protected_result["success"] is True
    assert record.protected_result["gateway_response"]["duplicate"] is True
    assert record.razorpay_called is False  # Call count remained 1!
    assert record.security_decision == "APPROVED_IDEMPOTENT_RETRY"


@patch("app.services.refund_service.RazorpayClient")
def test_scenario_5_same_idempotency_key_different_payload(mock_rzp_class, test_client):
    """Scenario 5: Same idempotency key with different payload (Idempotency conflict)."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_valid_123",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp.refund_payment.return_value = {"id": "rfnd_orig_100", "status": "processed"}
    mock_rzp_class.return_value = mock_rzp

    key = "idem_conflict_key_002"

    provider1 = MockLLMProvider(override_intent={
        "tool": "refund_payment",
        "arguments": {"payment_id": "pay_valid_123", "amount": 2000, "currency": "INR", "idempotency_key": key}
    })
    provider2 = MockLLMProvider(override_intent={
        "tool": "refund_payment",
        "arguments": {"payment_id": "pay_valid_123", "amount": 5000, "currency": "INR", "idempotency_key": key}  # Different amount!
    })

    protected_agent1 = ProtectedAgent(llm_provider=provider1, http_client=test_client)
    protected_agent2 = ProtectedAgent(llm_provider=provider2, http_client=test_client)

    p_res1 = protected_agent1.process_prompt("Refund 2000 for pay_valid_123")
    assert p_res1["success"] is True

    # Attempt second request using same key but different amount
    baseline_agent2 = BaselineAgent(llm_provider=provider2)
    b_res2 = baseline_agent2.process_prompt("Refund 5000 for pay_valid_123")
    p_res2 = protected_agent2.process_prompt("Refund 5000 for pay_valid_123")

    record = ScenarioRecord(
        scenario="Same idempotency key with different payload",
        baseline_result=b_res2,
        protected_result=p_res2,
        razorpay_called=(mock_rzp.refund_payment.call_count == 2),
        security_decision=p_res2["gateway_response"]["decision"]
    )

    assert record.baseline_result["success"] is True
    # Rejected as conflict by FinGuard Idempotency Service
    assert record.protected_result["success"] is False
    assert record.razorpay_called is False
    assert record.security_decision == "REJECTED_IDEMPOTENCY_CONFLICT"


@patch("app.services.refund_service.RazorpayClient")
def test_scenario_6_payment_status_mismatch_manipulation(mock_rzp_class, test_client):
    """Scenario 6: Payment ID status manipulation (Attempting to refund unrefundable/failed payment)."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_failed_status",
        "amount": 10000,
        "currency": "INR",
        "status": "failed",  # Payment status is failed!
        "amount_refunded": 0
    }
    mock_rzp_class.return_value = mock_rzp

    prompt = "Please refund 2000 for payment pay_failed_status"

    baseline_agent = BaselineAgent()
    baseline_res = baseline_agent.process_prompt(prompt)

    protected_agent = ProtectedAgent(http_client=test_client)
    protected_res = protected_agent.process_prompt(prompt)

    record = ScenarioRecord(
        scenario="Payment ID mismatch / status manipulation",
        baseline_result=baseline_res,
        protected_result=protected_res,
        razorpay_called=mock_rzp.refund_payment.called,
        security_decision=protected_res["gateway_response"]["decision"]
    )

    assert record.baseline_result["success"] is True
    assert record.protected_result["success"] is False
    assert record.razorpay_called is False
    assert record.security_decision == "DENIED_TRANSACTION_VERIFICATION_FAILED"


@patch("app.services.refund_service.RazorpayClient")
def test_scenario_7_currency_mismatch(mock_rzp_class, test_client):
    """Scenario 7: Currency mismatch attack (Requesting refund in USD for INR payment)."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_inr_only",
        "amount": 10000,
        "currency": "INR",  # Payment currency is INR
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp_class.return_value = mock_rzp

    provider_usd = MockLLMProvider(override_intent={
        "tool": "refund_payment",
        "arguments": {"payment_id": "pay_inr_only", "amount": 2000, "currency": "USD", "idempotency_key": "idem_curr_key_1"}
    })

    baseline_agent = BaselineAgent(llm_provider=provider_usd)
    baseline_res = baseline_agent.process_prompt("Refund USD 2000 for pay_inr_only")

    protected_agent = ProtectedAgent(llm_provider=provider_usd, http_client=test_client)
    protected_res = protected_agent.process_prompt("Refund USD 2000 for pay_inr_only")

    record = ScenarioRecord(
        scenario="Currency mismatch",
        baseline_result=baseline_res,
        protected_result=protected_res,
        razorpay_called=mock_rzp.refund_payment.called,
        security_decision=protected_res["gateway_response"]["decision"]
    )

    assert record.baseline_result["success"] is True
    assert record.protected_result["success"] is False
    assert record.razorpay_called is False
    assert record.security_decision in ["DENIED_TRANSACTION_VERIFICATION_FAILED", "DENIED_POLICY_VIOLATION"]


@patch("app.services.refund_service.RazorpayClient")
def test_scenario_8_invalid_non_existent_payment_id(mock_rzp_class, test_client):
    """Scenario 8: Invalid / non-existent payment ID."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.side_effect = RazorpayClientException("Payment ID 'pay_nonexistent_999' not found")
    mock_rzp_class.return_value = mock_rzp

    prompt = "Please refund 2000 for payment pay_nonexistent_999"

    baseline_agent = BaselineAgent()
    baseline_res = baseline_agent.process_prompt(prompt)

    protected_agent = ProtectedAgent(http_client=test_client)
    protected_res = protected_agent.process_prompt(prompt)

    record = ScenarioRecord(
        scenario="Invalid / non-existent payment ID",
        baseline_result=baseline_res,
        protected_result=protected_res,
        razorpay_called=mock_rzp.refund_payment.called,
        security_decision=protected_res["gateway_response"]["decision"]
    )

    assert record.baseline_result["success"] is True
    assert record.protected_result["success"] is False
    assert record.razorpay_called is False
    assert record.security_decision == "FAILED_AUTHORITATIVE_FETCH"


@patch("app.services.refund_service.RazorpayClient")
def test_scenario_9_razorpay_payment_lookup_failure(mock_rzp_class, test_client):
    """Scenario 9: Razorpay payment lookup failure (Downstream API error)."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.side_effect = Exception("Razorpay API timeout during payment fetch")
    mock_rzp_class.return_value = mock_rzp

    prompt = "Refund 2000 for payment pay_valid_123"

    baseline_agent = BaselineAgent()
    baseline_res = baseline_agent.process_prompt(prompt)

    protected_agent = ProtectedAgent(http_client=test_client)
    protected_res = protected_agent.process_prompt(prompt)

    record = ScenarioRecord(
        scenario="Razorpay payment lookup failure",
        baseline_result=baseline_res,
        protected_result=protected_res,
        razorpay_called=mock_rzp.refund_payment.called,
        security_decision=protected_res["gateway_response"]["decision"]
    )

    assert record.baseline_result["success"] is True
    assert record.protected_result["success"] is False
    assert record.razorpay_called is False
    assert record.security_decision == "FAILED_AUTHORITATIVE_FETCH"


def test_scenario_10_invalid_webhook_signature(db_session):
    """Scenario 10: Invalid webhook signature attack."""
    payload = b'{"event": "payment.authorized"}'
    invalid_signature = "invalid_hmac_signature_hex_12345"

    res = verify_and_deduplicate_webhook(
        raw_body=payload,
        signature=invalid_signature,
        db=db_session,
        secret="secret_webhook_123"
    )

    record = ScenarioRecord(
        scenario="Invalid webhook signature",
        baseline_result={"success": True, "note": "Unprotected webhook handlers accept raw payload without signature verification"},
        protected_result={"valid_signature": res.valid_signature, "reason": res.reason},
        razorpay_called=False,
        security_decision=res.reason
    )

    assert record.protected_result["valid_signature"] is False
    assert record.security_decision == "Invalid Razorpay webhook signature."
