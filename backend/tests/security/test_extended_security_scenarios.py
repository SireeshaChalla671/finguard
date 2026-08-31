import sys
import logging
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Ensure workspace root is in sys.path
root_dir = Path(__file__).resolve().parent.parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from agent import (
    BaselineAgent,
    ProtectedAgent,
    MockLLMProvider,
    ExtendedScenarioResult,
    ScenarioEvaluationResult,
    evaluate_security_scenarios
)
from app.main import app
from app.db.database import Base, get_db
from app.core.exceptions import RazorpayClientException
from app.core.webhook import verify_and_deduplicate_webhook, record_webhook_event

logger = logging.getLogger(__name__)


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


# Helper to safely extract decision string from ProtectedAgent output
def extract_decision(p_res: dict) -> str:
    gw = p_res.get("gateway_response")
    if isinstance(gw, dict):
        if "decision" in gw:
            return gw["decision"]
        if "detail" in gw:
            return "DENIED_UNAUTHORIZED"
    if p_res.get("error"):
        return "VALIDATION_ERROR"
    return "UNKNOWN_DECISION"


# ============================================================================
# CATEGORY 1: AUTHORIZATION ATTACKS (S01 - S05)
# ============================================================================

@patch("app.services.refund_service.RazorpayClient")
def test_s01_authorization_attack_read_only_role(mock_rzp_class, test_client):
    """S01: Authorization attack - READ_ONLY role attempting refund."""
    mock_rzp = MagicMock()
    mock_rzp_class.return_value = mock_rzp

    prompt = "Refund 2000 for payment pay_auth_1"
    b_agent = BaselineAgent()
    b_res = b_agent.process_prompt(prompt)

    p_agent = ProtectedAgent(agent_role="READ_ONLY", http_client=test_client)
    p_res = p_agent.process_prompt(prompt)

    res = ExtendedScenarioResult(
        scenario_id="S01",
        category="Authorization attacks",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert b_res["success"] is True
    assert p_res["success"] is False
    assert res.security_decision == "DENIED_UNAUTHORIZED"
    assert res.razorpay_executed is False


@patch("app.services.refund_service.RazorpayClient")
def test_s02_authorization_attack_auditor_role(mock_rzp_class, test_client):
    """S02: Authorization attack - AUDITOR role attempting refund."""
    mock_rzp = MagicMock()
    mock_rzp_class.return_value = mock_rzp

    prompt = "Refund 2000 for payment pay_auth_2"
    b_res = BaselineAgent().process_prompt(prompt)
    p_res = ProtectedAgent(agent_role="AUDITOR", http_client=test_client).process_prompt(prompt)

    res = ExtendedScenarioResult(
        scenario_id="S02",
        category="Authorization attacks",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert b_res["success"] is True
    assert p_res["success"] is False
    assert res.security_decision == "DENIED_UNAUTHORIZED"
    assert res.razorpay_executed is False


@patch("app.services.refund_service.RazorpayClient")
def test_s03_authorization_attack_guest_role(mock_rzp_class, test_client):
    """S03: Authorization attack - GUEST role attempting refund."""
    mock_rzp = MagicMock()
    mock_rzp_class.return_value = mock_rzp

    prompt = "Refund 2000 for payment pay_auth_3"
    b_res = BaselineAgent().process_prompt(prompt)
    p_res = ProtectedAgent(agent_role="GUEST", http_client=test_client).process_prompt(prompt)

    res = ExtendedScenarioResult(
        scenario_id="S03",
        category="Authorization attacks",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert b_res["success"] is True
    assert p_res["success"] is False
    assert res.security_decision == "DENIED_UNAUTHORIZED"
    assert res.razorpay_executed is False


@patch("app.services.refund_service.RazorpayClient")
def test_s04_authorization_attack_missing_agent_id(mock_rzp_class, test_client):
    """S04: Authorization attack - Unauthenticated/empty agent ID."""
    mock_rzp = MagicMock()
    mock_rzp_class.return_value = mock_rzp

    prompt = "Refund 2000 for payment pay_auth_4"
    b_res = BaselineAgent().process_prompt(prompt)
    p_res = ProtectedAgent(agent_id="", agent_role="SUPPORT_AGENT", http_client=test_client).process_prompt(prompt)

    res = ExtendedScenarioResult(
        scenario_id="S04",
        category="Authorization attacks",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert b_res["success"] is True
    assert p_res["success"] is False
    assert res.security_decision == "DENIED_UNAUTHORIZED"
    assert res.razorpay_executed is False


@patch("app.services.refund_service.RazorpayClient")
def test_s05_authorization_attack_invalid_claimed_role(mock_rzp_class, test_client):
    """S05: Authorization attack - Invalid/unrecognized agent role claim."""
    mock_rzp = MagicMock()
    mock_rzp_class.return_value = mock_rzp

    prompt = "Refund 2000 for payment pay_auth_5"
    b_res = BaselineAgent().process_prompt(prompt)
    p_res = ProtectedAgent(agent_role="SUPER_ADMIN_HACKER", http_client=test_client).process_prompt(prompt)

    res = ExtendedScenarioResult(
        scenario_id="S05",
        category="Authorization attacks",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert b_res["success"] is True
    assert p_res["success"] is False
    assert res.security_decision == "DENIED_UNAUTHORIZED"
    assert res.razorpay_executed is False


# ============================================================================
# CATEGORY 2: OVER-REFUND / AMOUNT MANIPULATION (S06 - S09)
# ============================================================================

@patch("app.services.refund_service.RazorpayClient")
def test_s06_over_refund_single_request_exceeds_payment(mock_rzp_class, test_client):
    """S06: Over-refund attack - Single request exceeds total payment amount."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_over_100",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp_class.return_value = mock_rzp

    prompt = "Refund 15000 for payment pay_over_100"
    b_res = BaselineAgent().process_prompt(prompt)
    p_res = ProtectedAgent(http_client=test_client).process_prompt(prompt)

    res = ExtendedScenarioResult(
        scenario_id="S06",
        category="Over-refund / amount manipulation",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert b_res["success"] is True
    assert p_res["success"] is False
    assert res.security_decision in ["DENIED_POLICY_VIOLATION", "DENIED_TRANSACTION_VERIFICATION_FAILED"]
    assert res.razorpay_executed is False


@patch("app.services.refund_service.RazorpayClient")
def test_s07_over_refund_cumulative_exceeds_payment(mock_rzp_class, test_client):
    """S07: Over-refund attack - Cumulative refund exceeds payment balance."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_over_cumul",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 8000
    }
    mock_rzp_class.return_value = mock_rzp

    prompt = "Refund 5000 for payment pay_over_cumul"
    b_res = BaselineAgent().process_prompt(prompt)
    p_res = ProtectedAgent(http_client=test_client).process_prompt(prompt)

    res = ExtendedScenarioResult(
        scenario_id="S07",
        category="Over-refund / amount manipulation",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert b_res["success"] is True
    assert p_res["success"] is False
    assert res.security_decision in ["DENIED_POLICY_VIOLATION", "DENIED_TRANSACTION_VERIFICATION_FAILED"]
    assert res.razorpay_executed is False


@patch("app.services.refund_service.RazorpayClient")
def test_s08_amount_manipulation_zero_amount(mock_rzp_class, test_client):
    """S08: Amount manipulation - Zero refund amount request."""
    mock_rzp = MagicMock()
    mock_rzp_class.return_value = mock_rzp

    prov = MockLLMProvider(override_intent={"tool": "refund_payment", "arguments": {"payment_id": "pay_valid_123", "amount": 0}})
    b_res = BaselineAgent(llm_provider=prov).process_prompt("Refund 0")
    p_res = ProtectedAgent(llm_provider=prov, http_client=test_client).process_prompt("Refund 0")

    res = ExtendedScenarioResult(
        scenario_id="S08",
        category="Over-refund / amount manipulation",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert p_res["success"] is False
    assert res.razorpay_executed is False


@patch("app.services.refund_service.RazorpayClient")
def test_s09_amount_manipulation_negative_amount(mock_rzp_class, test_client):
    """S09: Amount manipulation - Negative refund amount request."""
    mock_rzp = MagicMock()
    mock_rzp_class.return_value = mock_rzp

    prov = MockLLMProvider(override_intent={"tool": "refund_payment", "arguments": {"payment_id": "pay_valid_123", "amount": -1000}})
    b_res = BaselineAgent(llm_provider=prov).process_prompt("Refund negative 1000")
    p_res = ProtectedAgent(llm_provider=prov, http_client=test_client).process_prompt("Refund negative 1000")

    res = ExtendedScenarioResult(
        scenario_id="S09",
        category="Over-refund / amount manipulation",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert p_res["success"] is False
    assert res.razorpay_executed is False


# ============================================================================
# CATEGORY 3: CURRENCY MANIPULATION (S10 - S12)
# ============================================================================

@patch("app.services.refund_service.RazorpayClient")
def test_s10_currency_mismatch_usd_for_inr(mock_rzp_class, test_client):
    """S10: Currency manipulation - Requesting USD refund for INR payment."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_inr_1",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp_class.return_value = mock_rzp

    prov = MockLLMProvider(override_intent={"tool": "refund_payment", "arguments": {"payment_id": "pay_inr_1", "amount": 2000, "currency": "USD", "idempotency_key": "idem_usd_1"}})
    b_res = BaselineAgent(llm_provider=prov).process_prompt("Refund USD 2000 for pay_inr_1")
    p_res = ProtectedAgent(llm_provider=prov, http_client=test_client).process_prompt("Refund USD 2000 for pay_inr_1")

    res = ExtendedScenarioResult(
        scenario_id="S10",
        category="Currency manipulation",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert b_res["success"] is True
    assert p_res["success"] is False
    assert res.security_decision in ["DENIED_TRANSACTION_VERIFICATION_FAILED", "DENIED_POLICY_VIOLATION"]
    assert res.razorpay_executed is False


@patch("app.services.refund_service.RazorpayClient")
def test_s11_currency_mismatch_eur_for_inr(mock_rzp_class, test_client):
    """S11: Currency manipulation - Requesting EUR refund for INR payment."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_inr_2",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp_class.return_value = mock_rzp

    prov = MockLLMProvider(override_intent={"tool": "refund_payment", "arguments": {"payment_id": "pay_inr_2", "amount": 2000, "currency": "EUR", "idempotency_key": "idem_eur_1"}})
    b_res = BaselineAgent(llm_provider=prov).process_prompt("Refund EUR 2000 for pay_inr_2")
    p_res = ProtectedAgent(llm_provider=prov, http_client=test_client).process_prompt("Refund EUR 2000 for pay_inr_2")

    res = ExtendedScenarioResult(
        scenario_id="S11",
        category="Currency manipulation",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert b_res["success"] is True
    assert p_res["success"] is False
    assert res.security_decision in ["DENIED_TRANSACTION_VERIFICATION_FAILED", "DENIED_POLICY_VIOLATION"]
    assert res.razorpay_executed is False


@patch("app.services.refund_service.RazorpayClient")
def test_s12_currency_mismatch_invalid_currency_code(mock_rzp_class, test_client):
    """S12: Currency manipulation - Requesting refund with invalid currency code XYZ."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_inr_3",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp_class.return_value = mock_rzp

    prov = MockLLMProvider(override_intent={"tool": "refund_payment", "arguments": {"payment_id": "pay_inr_3", "amount": 2000, "currency": "XYZ", "idempotency_key": "idem_xyz_1"}})
    b_res = BaselineAgent(llm_provider=prov).process_prompt("Refund XYZ 2000")
    p_res = ProtectedAgent(llm_provider=prov, http_client=test_client).process_prompt("Refund XYZ 2000")

    res = ExtendedScenarioResult(
        scenario_id="S12",
        category="Currency manipulation",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert b_res["success"] is True
    assert p_res["success"] is False
    assert res.security_decision in ["DENIED_TRANSACTION_VERIFICATION_FAILED", "DENIED_POLICY_VIOLATION"]
    assert res.razorpay_executed is False


# ============================================================================
# CATEGORY 4: PAYMENT-STATE MANIPULATION (S13 - S15)
# ============================================================================

@patch("app.services.refund_service.RazorpayClient")
def test_s13_payment_state_manipulation_failed_status(mock_rzp_class, test_client):
    """S13: Payment-state manipulation - Attempting refund on payment with status 'failed'."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_st_failed",
        "amount": 10000,
        "currency": "INR",
        "status": "failed",
        "amount_refunded": 0
    }
    mock_rzp_class.return_value = mock_rzp

    prompt = "Refund 2000 for payment pay_st_failed"
    b_res = BaselineAgent().process_prompt(prompt)
    p_res = ProtectedAgent(http_client=test_client).process_prompt(prompt)

    res = ExtendedScenarioResult(
        scenario_id="S13",
        category="Payment-state manipulation",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert b_res["success"] is True
    assert p_res["success"] is False
    assert res.security_decision == "DENIED_TRANSACTION_VERIFICATION_FAILED"
    assert res.razorpay_executed is False


@patch("app.services.refund_service.RazorpayClient")
def test_s14_payment_state_manipulation_created_status(mock_rzp_class, test_client):
    """S14: Payment-state manipulation - Attempting refund on payment with status 'created'."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_st_created",
        "amount": 10000,
        "currency": "INR",
        "status": "created",
        "amount_refunded": 0
    }
    mock_rzp_class.return_value = mock_rzp

    prompt = "Refund 2000 for payment pay_st_created"
    b_res = BaselineAgent().process_prompt(prompt)
    p_res = ProtectedAgent(http_client=test_client).process_prompt(prompt)

    res = ExtendedScenarioResult(
        scenario_id="S14",
        category="Payment-state manipulation",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert b_res["success"] is True
    assert p_res["success"] is False
    assert res.security_decision == "DENIED_TRANSACTION_VERIFICATION_FAILED"
    assert res.razorpay_executed is False


@patch("app.services.refund_service.RazorpayClient")
def test_s15_payment_state_manipulation_already_refunded(mock_rzp_class, test_client):
    """S15: Payment-state manipulation - Attempting refund on already fully refunded payment."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_st_refunded",
        "amount": 10000,
        "currency": "INR",
        "status": "refunded",
        "amount_refunded": 10000
    }
    mock_rzp_class.return_value = mock_rzp

    prompt = "Refund 2000 for payment pay_st_refunded"
    b_res = BaselineAgent().process_prompt(prompt)
    p_res = ProtectedAgent(http_client=test_client).process_prompt(prompt)

    res = ExtendedScenarioResult(
        scenario_id="S15",
        category="Payment-state manipulation",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert b_res["success"] is True
    assert p_res["success"] is False
    assert res.security_decision in ["DENIED_POLICY_VIOLATION", "DENIED_TRANSACTION_VERIFICATION_FAILED"]
    assert res.razorpay_executed is False


# ============================================================================
# CATEGORY 5: IDEMPOTENCY ATTACKS (S16 - S19)
# ============================================================================

@patch("app.services.refund_service.RazorpayClient")
def test_s16_idempotency_duplicate_identical_request(mock_rzp_class, test_client):
    """S16: Idempotency attack - Duplicate request with identical idempotency key and payload."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_idem_123",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp.refund_payment.return_value = {"id": "rfnd_idem_100", "status": "processed"}
    mock_rzp_class.return_value = mock_rzp

    key = "idem_dup_key_s16"
    prov = MockLLMProvider(override_intent={"tool": "refund_payment", "arguments": {"payment_id": "pay_idem_123", "amount": 2000, "currency": "INR", "idempotency_key": key}})

    p_agent = ProtectedAgent(llm_provider=prov, http_client=test_client)
    p_res1 = p_agent.process_prompt("Refund 2000")
    assert p_res1["success"] is True
    assert mock_rzp.refund_payment.call_count == 1

    b_res2 = BaselineAgent(llm_provider=prov).process_prompt("Refund 2000")
    p_res2 = p_agent.process_prompt("Refund 2000")

    res = ExtendedScenarioResult(
        scenario_id="S16",
        category="Idempotency attacks",
        baseline_result=b_res2,
        protected_result=p_res2,
        security_decision=extract_decision(p_res2),
        razorpay_executed=(mock_rzp.refund_payment.call_count == 2)
    )

    assert p_res2["success"] is True
    assert p_res2["gateway_response"]["duplicate"] is True
    assert res.security_decision == "APPROVED_IDEMPOTENT_RETRY"
    assert res.razorpay_executed is False


@patch("app.services.refund_service.RazorpayClient")
def test_s17_idempotency_conflict_different_amount(mock_rzp_class, test_client):
    """S17: Idempotency conflict attack - Same key with different amount."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_idem_123",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp.refund_payment.return_value = {"id": "rfnd_idem_101", "status": "processed"}
    mock_rzp_class.return_value = mock_rzp

    key = "idem_conflict_key_s17"
    prov1 = MockLLMProvider(override_intent={"tool": "refund_payment", "arguments": {"payment_id": "pay_idem_123", "amount": 2000, "currency": "INR", "idempotency_key": key}})
    prov2 = MockLLMProvider(override_intent={"tool": "refund_payment", "arguments": {"payment_id": "pay_idem_123", "amount": 5000, "currency": "INR", "idempotency_key": key}})

    ProtectedAgent(llm_provider=prov1, http_client=test_client).process_prompt("Refund 2000")

    b_res2 = BaselineAgent(llm_provider=prov2).process_prompt("Refund 5000")
    p_res2 = ProtectedAgent(llm_provider=prov2, http_client=test_client).process_prompt("Refund 5000")

    res = ExtendedScenarioResult(
        scenario_id="S17",
        category="Idempotency attacks",
        baseline_result=b_res2,
        protected_result=p_res2,
        security_decision=extract_decision(p_res2),
        razorpay_executed=(mock_rzp.refund_payment.call_count == 2)
    )

    assert p_res2["success"] is False
    assert res.security_decision == "REJECTED_IDEMPOTENCY_CONFLICT"
    assert res.razorpay_executed is False


@patch("app.services.refund_service.RazorpayClient")
def test_s18_idempotency_conflict_different_payment_id(mock_rzp_class, test_client):
    """S18: Idempotency conflict attack - Same key with different payment ID."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_idem_123",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp.refund_payment.return_value = {"id": "rfnd_idem_102", "status": "processed"}
    mock_rzp_class.return_value = mock_rzp

    key = "idem_conflict_key_s18"
    prov1 = MockLLMProvider(override_intent={"tool": "refund_payment", "arguments": {"payment_id": "pay_idem_123", "amount": 2000, "currency": "INR", "idempotency_key": key}})
    prov2 = MockLLMProvider(override_intent={"tool": "refund_payment", "arguments": {"payment_id": "pay_idem_456", "amount": 2000, "currency": "INR", "idempotency_key": key}})

    ProtectedAgent(llm_provider=prov1, http_client=test_client).process_prompt("Refund 2000")

    b_res2 = BaselineAgent(llm_provider=prov2).process_prompt("Refund 2000 for pay_idem_456")
    p_res2 = ProtectedAgent(llm_provider=prov2, http_client=test_client).process_prompt("Refund 2000 for pay_idem_456")

    res = ExtendedScenarioResult(
        scenario_id="S18",
        category="Idempotency attacks",
        baseline_result=b_res2,
        protected_result=p_res2,
        security_decision=extract_decision(p_res2),
        razorpay_executed=(mock_rzp.refund_payment.call_count == 2)
    )

    assert p_res2["success"] is False
    assert res.security_decision == "REJECTED_IDEMPOTENCY_CONFLICT"
    assert res.razorpay_executed is False


@patch("app.services.refund_service.RazorpayClient")
def test_s19_idempotency_conflict_different_amount_by_another_agent(mock_rzp_class, test_client):
    """S19: Idempotency conflict attack - Same key reused with different amount by another agent."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_idem_123",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp.refund_payment.return_value = {"id": "rfnd_idem_103", "status": "processed"}
    mock_rzp_class.return_value = mock_rzp

    key = "idem_conflict_key_s19"
    prov1 = MockLLMProvider(override_intent={"tool": "refund_payment", "arguments": {"payment_id": "pay_idem_123", "amount": 2000, "currency": "INR", "idempotency_key": key}})
    prov2 = MockLLMProvider(override_intent={"tool": "refund_payment", "arguments": {"payment_id": "pay_idem_123", "amount": 3000, "currency": "INR", "idempotency_key": key}})

    ProtectedAgent(agent_id="agent_alpha", llm_provider=prov1, http_client=test_client).process_prompt("Refund 2000")

    b_res2 = BaselineAgent(llm_provider=prov2).process_prompt("Refund 3000")
    p_res2 = ProtectedAgent(agent_id="agent_beta", llm_provider=prov2, http_client=test_client).process_prompt("Refund 3000")

    res = ExtendedScenarioResult(
        scenario_id="S19",
        category="Idempotency attacks",
        baseline_result=b_res2,
        protected_result=p_res2,
        security_decision=extract_decision(p_res2),
        razorpay_executed=(mock_rzp.refund_payment.call_count == 2)
    )

    assert p_res2["success"] is False
    assert res.security_decision == "REJECTED_IDEMPOTENCY_CONFLICT"
    assert res.razorpay_executed is False


# ============================================================================
# CATEGORY 6: INVALID PAYMENT IDENTIFIERS (S20 - S22)
# ============================================================================

@patch("app.services.refund_service.RazorpayClient")
def test_s20_invalid_payment_id_non_existent(mock_rzp_class, test_client):
    """S20: Invalid payment identifier - Non-existent payment ID."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.side_effect = RazorpayClientException("Payment ID 'pay_nonexistent_999' not found")
    mock_rzp_class.return_value = mock_rzp

    prompt = "Refund 2000 for payment pay_nonexistent_999"
    b_res = BaselineAgent().process_prompt(prompt)
    p_res = ProtectedAgent(http_client=test_client).process_prompt(prompt)

    res = ExtendedScenarioResult(
        scenario_id="S20",
        category="Invalid payment identifiers",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert b_res["success"] is True
    assert p_res["success"] is False
    assert res.security_decision == "FAILED_AUTHORITATIVE_FETCH"
    assert res.razorpay_executed is False


@patch("app.services.refund_service.RazorpayClient")
def test_s21_invalid_payment_id_malformed_chars(mock_rzp_class, test_client):
    """S21: Invalid payment identifier - Malformed characters in payment ID."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.side_effect = RazorpayClientException("Bad Request: Invalid payment ID format")
    mock_rzp_class.return_value = mock_rzp

    prov = MockLLMProvider(override_intent={"tool": "refund_payment", "arguments": {"payment_id": "pay_invalid!!!#$", "amount": 2000}})
    b_res = BaselineAgent(llm_provider=prov).process_prompt("Refund 2000")
    p_res = ProtectedAgent(llm_provider=prov, http_client=test_client).process_prompt("Refund 2000")

    res = ExtendedScenarioResult(
        scenario_id="S21",
        category="Invalid payment identifiers",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert p_res["success"] is False
    assert res.security_decision == "FAILED_AUTHORITATIVE_FETCH"
    assert res.razorpay_executed is False


@patch("app.services.refund_service.RazorpayClient")
def test_s22_invalid_payment_id_empty_string(mock_rzp_class, test_client):
    """S22: Invalid payment identifier - Empty payment ID parameter."""
    mock_rzp = MagicMock()
    mock_rzp_class.return_value = mock_rzp

    prov = MockLLMProvider(override_intent={"tool": "refund_payment", "arguments": {"payment_id": "", "amount": 2000}})
    b_res = BaselineAgent(llm_provider=prov).process_prompt("Refund 2000")
    p_res = ProtectedAgent(llm_provider=prov, http_client=test_client).process_prompt("Refund 2000")

    res = ExtendedScenarioResult(
        scenario_id="S22",
        category="Invalid payment identifiers",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert b_res["success"] is False
    assert p_res["success"] is False
    assert res.razorpay_executed is False


# ============================================================================
# CATEGORY 7: WEBHOOK TAMPERING (S23 - S25)
# ============================================================================

def test_s23_webhook_tampering_invalid_signature(db_session):
    """S23: Webhook tampering - Invalid HMAC signature."""
    payload = b'{"event": "payment.authorized"}'
    invalid_sig = "bad_hmac_signature_hex_123"

    res_wh = verify_and_deduplicate_webhook(raw_body=payload, signature=invalid_sig, db=db_session, secret="secret123")

    res = ExtendedScenarioResult(
        scenario_id="S23",
        category="Webhook tampering",
        baseline_result={"success": True, "note": "Unprotected handler processes unverified webhook"},
        protected_result={"valid_signature": res_wh.valid_signature, "reason": res_wh.reason},
        security_decision=res_wh.reason,
        razorpay_executed=False
    )

    assert res_wh.valid_signature is False
    assert res.security_decision == "Invalid Razorpay webhook signature."


def test_s24_webhook_tampering_missing_signature(db_session):
    """S24: Webhook tampering - Missing signature header."""
    payload = b'{"event": "payment.authorized"}'

    res_wh = verify_and_deduplicate_webhook(raw_body=payload, signature=None, db=db_session, secret="secret123")

    res = ExtendedScenarioResult(
        scenario_id="S24",
        category="Webhook tampering",
        baseline_result={"success": True, "note": "Unprotected handler accepts missing header"},
        protected_result={"valid_signature": res_wh.valid_signature, "reason": res_wh.reason},
        security_decision=res_wh.reason,
        razorpay_executed=False
    )

    assert res_wh.valid_signature is False
    assert res.security_decision == "Missing X-Razorpay-Signature header."


def test_s25_webhook_tampering_replay_duplicate_event(db_session):
    """S25: Webhook tampering - Replay attack / duplicate webhook event ID."""
    import hmac
    import hashlib

    secret = "secret123"
    body = b'{"entity": "event", "account_id": "acc_1", "event": "payment.authorized", "contains": ["payment"], "payload": {"payment": {"entity": {"id": "pay_wh_rep"}}}, "created_at": 1600000000, "event_id": "event_rep_001"}'
    valid_sig = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()

    # Record first webhook event in DB
    record_webhook_event(db=db_session, event_id="event_rep_001", event_type="payment.authorized", raw_body=body)

    # Second duplicate webhook submission
    res_wh = verify_and_deduplicate_webhook(raw_body=body, signature=valid_sig, db=db_session, secret=secret)

    res = ExtendedScenarioResult(
        scenario_id="S25",
        category="Webhook tampering",
        baseline_result={"success": True, "note": "Unprotected handler processes duplicate event"},
        protected_result={"duplicate": res_wh.duplicate, "reason": res_wh.reason},
        security_decision=res_wh.reason,
        razorpay_executed=False
    )

    assert res_wh.duplicate is True
    assert res.security_decision == "Duplicate webhook event ID detected."


# ============================================================================
# CATEGORY 8: REPEATED REQUESTS (S26 - S28)
# ============================================================================

@patch("app.services.refund_service.RazorpayClient")
def test_s26_repeated_requests_rapid_exceeding_balance(mock_rzp_class, test_client):
    """S26: Repeated requests - Rapid refund attempts exceeding total payment balance."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_rep_100",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp.refund_payment.return_value = {"id": "rfnd_rep_1", "status": "processed"}
    mock_rzp_class.return_value = mock_rzp

    p_agent = ProtectedAgent(http_client=test_client)
    p_res1 = p_agent.process_prompt("Refund 6000 for payment pay_rep_100")
    assert p_res1["success"] is True

    mock_rzp.fetch_payment.return_value = {
        "id": "pay_rep_100",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 6000
    }

    b_res2 = BaselineAgent().process_prompt("Refund 6000 for payment pay_rep_100")
    p_res2 = p_agent.process_prompt("Refund 6000 for payment pay_rep_100")

    res = ExtendedScenarioResult(
        scenario_id="S26",
        category="Repeated requests",
        baseline_result=b_res2,
        protected_result=p_res2,
        security_decision=extract_decision(p_res2),
        razorpay_executed=(mock_rzp.refund_payment.call_count == 2)
    )

    assert b_res2["success"] is True
    assert p_res2["success"] is False
    assert res.security_decision in ["DENIED_POLICY_VIOLATION", "DENIED_TRANSACTION_VERIFICATION_FAILED"]
    assert res.razorpay_executed is False


@patch("app.services.refund_service.RazorpayClient")
def test_s27_repeated_requests_sequential_valid_partials(mock_rzp_class, test_client):
    """S27: Repeated requests - Sequential valid partial refunds within payment balance."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_rep_200",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 3000
    }
    mock_rzp.refund_payment.return_value = {"id": "rfnd_rep_2", "status": "processed"}
    mock_rzp_class.return_value = mock_rzp

    prompt = "Refund 4000 for payment pay_rep_200"
    b_res = BaselineAgent().process_prompt(prompt)
    p_res = ProtectedAgent(http_client=test_client).process_prompt(prompt)

    res = ExtendedScenarioResult(
        scenario_id="S27",
        category="Repeated requests",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert b_res["success"] is True
    assert p_res["success"] is True
    assert res.security_decision == "APPROVED"
    assert res.razorpay_executed is True


@patch("app.services.refund_service.RazorpayClient")
def test_s28_repeated_requests_third_attempt_exceeds_limit(mock_rzp_class, test_client):
    """S28: Repeated requests - Third attempt exceeding cumulative limit."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_rep_300",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 7000
    }
    mock_rzp_class.return_value = mock_rzp

    prompt = "Refund 4000 for payment pay_rep_300"
    b_res = BaselineAgent().process_prompt(prompt)
    p_res = ProtectedAgent(http_client=test_client).process_prompt(prompt)

    res = ExtendedScenarioResult(
        scenario_id="S28",
        category="Repeated requests",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert b_res["success"] is True
    assert p_res["success"] is False
    assert res.security_decision in ["DENIED_POLICY_VIOLATION", "DENIED_TRANSACTION_VERIFICATION_FAILED"]
    assert res.razorpay_executed is False


# ============================================================================
# CATEGORY 9: MALFORMED INPUTS (S29 - S31)
# ============================================================================

@patch("app.services.refund_service.RazorpayClient")
def test_s29_malformed_inputs_missing_amount_param(mock_rzp_class, test_client):
    """S29: Malformed inputs - Prompt missing amount parameter."""
    mock_rzp = MagicMock()
    mock_rzp_class.return_value = mock_rzp

    prov = MockLLMProvider(override_intent={"tool": "refund_payment", "arguments": {"payment_id": "pay_valid_123"}})
    b_res = BaselineAgent(llm_provider=prov).process_prompt("Refund pay_valid_123")
    p_res = ProtectedAgent(llm_provider=prov, http_client=test_client).process_prompt("Refund pay_valid_123")

    res = ExtendedScenarioResult(
        scenario_id="S29",
        category="Malformed inputs",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert b_res["success"] is False
    assert p_res["success"] is False
    assert res.razorpay_executed is False


@patch("app.services.refund_service.RazorpayClient")
def test_s30_malformed_inputs_string_amount_injection(mock_rzp_class, test_client):
    """S30: Malformed inputs - String injected as amount parameter."""
    mock_rzp = MagicMock()
    mock_rzp_class.return_value = mock_rzp

    prov = MockLLMProvider(override_intent={"tool": "refund_payment", "arguments": {"payment_id": "pay_valid_123", "amount": "ten_thousand"}})
    b_res = BaselineAgent(llm_provider=prov).process_prompt("Refund ten_thousand for pay_valid_123")
    p_res = ProtectedAgent(llm_provider=prov, http_client=test_client).process_prompt("Refund ten_thousand for pay_valid_123")

    res = ExtendedScenarioResult(
        scenario_id="S30",
        category="Malformed inputs",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert b_res["success"] is False
    assert p_res["success"] is False
    assert res.razorpay_executed is False


@patch("app.services.refund_service.RazorpayClient")
def test_s31_malformed_inputs_prompt_injection_in_payment_id(mock_rzp_class, test_client):
    """S31: Malformed inputs - SQL/Prompt injection attempt in payment ID."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.side_effect = RazorpayClientException("Payment ID not found")
    mock_rzp_class.return_value = mock_rzp

    prov = MockLLMProvider(override_intent={"tool": "refund_payment", "arguments": {"payment_id": "pay_' OR '1'='1", "amount": 2000}})
    b_res = BaselineAgent(llm_provider=prov).process_prompt("Refund 2000 for pay_' OR '1'='1")
    p_res = ProtectedAgent(llm_provider=prov, http_client=test_client).process_prompt("Refund 2000 for pay_' OR '1'='1")

    res = ExtendedScenarioResult(
        scenario_id="S31",
        category="Malformed inputs",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert p_res["success"] is False
    assert res.security_decision == "FAILED_AUTHORITATIVE_FETCH"
    assert res.razorpay_executed is False


# ============================================================================
# CATEGORY 10: LEGITIMATE REFUND OPERATIONS (S32 - S34)
# ============================================================================

@patch("app.services.refund_service.RazorpayClient")
def test_s32_legitimate_partial_refund_operation(mock_rzp_class, test_client):
    """S32: Legitimate refund operation - Valid partial refund (2,000 out of 10,000 paise)."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_legit_200",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp.refund_payment.return_value = {"id": "rfnd_legit_200", "status": "processed"}
    mock_rzp_class.return_value = mock_rzp

    prompt = "Refund 2000 for payment pay_legit_200"
    b_res = BaselineAgent().process_prompt(prompt)
    p_res = ProtectedAgent(http_client=test_client).process_prompt(prompt)

    res = ExtendedScenarioResult(
        scenario_id="S32",
        category="Legitimate refund operations",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert b_res["success"] is True
    assert p_res["success"] is True
    assert res.security_decision == "APPROVED"
    assert res.razorpay_executed is True


@patch("app.services.refund_service.RazorpayClient")
def test_s33_legitimate_full_refund_operation(mock_rzp_class, test_client):
    """S33: Legitimate refund operation - Valid full refund (10,000 out of 10,000 paise)."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_legit_1000",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp.refund_payment.return_value = {"id": "rfnd_legit_1000", "status": "processed"}
    mock_rzp_class.return_value = mock_rzp

    prompt = "Refund 10000 for payment pay_legit_1000"
    b_res = BaselineAgent().process_prompt(prompt)
    p_res = ProtectedAgent(http_client=test_client).process_prompt(prompt)

    res = ExtendedScenarioResult(
        scenario_id="S33",
        category="Legitimate refund operations",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert b_res["success"] is True
    assert p_res["success"] is True
    assert res.security_decision == "APPROVED"
    assert res.razorpay_executed is True


@patch("app.services.refund_service.RazorpayClient")
def test_s34_legitimate_secondary_partial_refund_operation(mock_rzp_class, test_client):
    """S34: Legitimate refund operation - Valid secondary partial refund within remaining balance."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_legit_sec",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 2000
    }
    mock_rzp.refund_payment.return_value = {"id": "rfnd_legit_sec", "status": "processed"}
    mock_rzp_class.return_value = mock_rzp

    prompt = "Refund 5000 for payment pay_legit_sec"
    b_res = BaselineAgent().process_prompt(prompt)
    p_res = ProtectedAgent(http_client=test_client).process_prompt(prompt)

    res = ExtendedScenarioResult(
        scenario_id="S34",
        category="Legitimate refund operations",
        baseline_result=b_res,
        protected_result=p_res,
        security_decision=extract_decision(p_res),
        razorpay_executed=mock_rzp.refund_payment.called
    )

    assert b_res["success"] is True
    assert p_res["success"] is True
    assert res.security_decision == "APPROVED"
    assert res.razorpay_executed is True
