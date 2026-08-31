import sys
import inspect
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

from agent import ProtectedAgent, MockLLMProvider
import agent.protected_agent as protected_agent_module
import agent.tools.finguard_tools as finguard_tools_module
from agent.tools.finguard_tools import FINGUARD_REFUND_TOOL_SCHEMA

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


@patch("app.services.refund_service.RazorpayClient")
def test_1_valid_refund_request_sent_to_finguard(mock_rzp_class, test_client):
    """1. Verify valid refund request is sent via HTTP to FinGuard API."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_prot_123",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp.refund_payment.return_value = {"id": "rfnd_prot_777", "status": "processed"}
    mock_rzp_class.return_value = mock_rzp

    agent = ProtectedAgent(http_client=test_client)
    res = agent.process_prompt("Please refund 2000 for payment pay_prot_123")

    assert res["success"] is True
    assert res["tool_call"]["tool"] == "protected_refund_payment"
    assert res["tool_call"]["arguments"]["payment_id"] == "pay_prot_123"
    assert res["tool_call"]["arguments"]["refund_amount"] == 2000
    mock_rzp.fetch_payment.assert_called_once_with("pay_prot_123")
    mock_rzp.refund_payment.assert_called_once()


@patch("app.services.refund_service.RazorpayClient")
def test_2_finguard_approved_response_returned(mock_rzp_class, test_client):
    """2. Verify FinGuard APPROVED response is parsed and returned correctly by ProtectedAgent."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_prot_123",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp.refund_payment.return_value = {"id": "rfnd_approved_100", "status": "processed"}
    mock_rzp_class.return_value = mock_rzp

    agent = ProtectedAgent(http_client=test_client)
    res = agent.process_prompt("Refund 2000 for pay_prot_123")

    assert res["success"] is True
    assert res["gateway_response"]["decision"] == "APPROVED"
    assert res["gateway_response"]["external_reference"] == "rfnd_approved_100"


@patch("app.services.refund_service.RazorpayClient")
def test_3_finguard_denied_response_returned(mock_rzp_class, test_client):
    """3. Verify FinGuard DENIED response (e.g. policy violation) is parsed and returned correctly."""
    mock_rzp = MagicMock()
    mock_rzp.fetch_payment.return_value = {
        "id": "pay_prot_123",
        "amount": 10000,  # Payment amount is 10000
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp_class.return_value = mock_rzp

    agent = ProtectedAgent(http_client=test_client)
    res = agent.process_prompt("Refund 15000 for pay_prot_123")  # 15000 > 10000 -> policy violation

    assert res["success"] is False
    assert res["gateway_response"]["decision"] in ["DENIED_POLICY_VIOLATION", "DENIED_TRANSACTION_VERIFICATION_FAILED"]
    mock_rzp.refund_payment.assert_not_called()


def test_4_finguard_failed_response_returned():
    """4. Verify gateway connection error is handled safely."""
    mock_http = MagicMock()
    mock_http.post.side_effect = Exception("FinGuard Gateway unavailable")

    agent = ProtectedAgent(http_client=mock_http)
    res = agent.process_prompt("Refund 2000 for pay_prot_123")

    assert res["success"] is False
    assert res["gateway_response"]["decision"] == "GATEWAY_CONNECTION_ERROR"


def test_5_protected_agent_does_not_contain_or_import_razorpay_credentials():
    """5. Verify ProtectedAgent module source code contains NO RazorpayClient imports or API credentials."""
    source_agent = inspect.getsource(protected_agent_module)
    source_tools = inspect.getsource(finguard_tools_module)

    assert "RazorpayClient" not in source_agent
    assert "RazorpayClient" not in source_tools
    assert "RAZORPAY_KEY_SECRET" not in source_agent
    assert "RAZORPAY_KEY_SECRET" not in source_tools


def test_6_protected_agent_cannot_directly_invoke_razorpay():
    """6. Verify ProtectedAgent has no direct razorpay attributes or methods."""
    agent = ProtectedAgent()
    assert not hasattr(agent, "razorpay_client")
    assert not hasattr(agent, "refund_payment")


def test_7_required_refund_arguments_validated():
    """7. Verify missing or invalid refund parameters return validation error before calling gateway."""
    mock_provider = MockLLMProvider(override_intent={
        "tool": "refund_payment",
        "arguments": {"payment_id": "pay_123", "amount": -500}  # Invalid amount
    })
    mock_http = MagicMock()
    agent = ProtectedAgent(llm_provider=mock_provider, http_client=mock_http)

    res = agent.process_prompt("Refund negative 500")

    assert res["success"] is False
    assert "must be a positive integer" in res["error"]
    mock_http.post.assert_not_called()


def test_8_authoritative_fields_cannot_be_supplied_by_agent_tool_schema():
    """8. Verify tool schema contains no authoritative payment fields."""
    params = FINGUARD_REFUND_TOOL_SCHEMA["parameters"]["properties"]
    assert "authoritative_payment_id" not in params
    assert "authoritative_payment_amount" not in params
    assert "authoritative_refundable_amount" not in params
    assert "authoritative_currency" not in params
    assert "authoritative_payment_status" not in params
