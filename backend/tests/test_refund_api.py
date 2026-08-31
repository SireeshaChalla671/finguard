from unittest.mock import patch, MagicMock
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.db.database import Base, get_db
from app.core.exceptions import RazorpayClientException


@pytest.fixture
def db_session():
    """Provides an isolated SQLite in-memory database session for API testing."""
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
def client(db_session):
    """Provides FastAPI TestClient with overridden database session dependency."""
    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def valid_payload():
    """Provides a valid refund request payload without authoritative fields."""
    return {
        "payment_id": "pay_test_api_123",
        "refund_amount": 2000,
        "currency": "INR",
        "idempotency_key": "idem_api_key_00100",
        "is_repeated_attempt": False,
        "has_optional_context": True
    }


@pytest.fixture
def valid_headers():
    """Provides valid agent authentication headers."""
    return {
        "X-Agent-ID": "support_agent_007",
        "X-Agent-Role": "SUPPORT_AGENT"
    }


@patch("app.services.refund_service.RazorpayClient")
def test_1_valid_authorized_refund_request(mock_rzp_class, client, valid_payload, valid_headers):
    """1. Verify valid authorized refund request succeeds via API using authoritative Razorpay data."""
    mock_instance = MagicMock()
    mock_instance.fetch_payment.return_value = {
        "id": "pay_test_api_123",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_instance.refund_payment.return_value = {"id": "rfnd_api_test_777", "status": "processed"}
    mock_rzp_class.return_value = mock_instance

    response = client.post("/api/v1/refunds", json=valid_payload, headers=valid_headers)

    assert response.status_code == 200
    res = response.json()
    assert res["success"] is True
    assert res["decision"] == "APPROVED"
    assert res["external_reference"] == "rfnd_api_test_777"
    assert res["duplicate"] is False
    mock_instance.fetch_payment.assert_called_once_with("pay_test_api_123")


def test_2_missing_authentication(client, valid_payload):
    """2. Verify missing authentication headers returns HTTP 401."""
    response = client.post("/api/v1/refunds", json=valid_payload)
    assert response.status_code == 401
    assert "Missing authentication credentials" in response.json()["detail"]


def test_3_invalid_role(client, valid_payload):
    """3. Verify invalid agent role in header returns HTTP 401."""
    headers = {"X-Agent-ID": "bad_agent", "X-Agent-Role": "SUPER_ADMIN_INVALID"}
    response = client.post("/api/v1/refunds", json=valid_payload, headers=headers)
    assert response.status_code == 401
    assert "Invalid agent role specified" in response.json()["detail"]


@patch("app.services.refund_service.RazorpayClient")
def test_4_unauthorized_refund_operation(mock_rzp_class, client, valid_payload):
    """4. Verify READ_ONLY role receives DENIED_UNAUTHORIZED and Razorpay is NOT called."""
    mock_instance = MagicMock()
    mock_rzp_class.return_value = mock_instance

    headers = {"X-Agent-ID": "readonly_user", "X-Agent-Role": "READ_ONLY"}
    response = client.post("/api/v1/refunds", json=valid_payload, headers=headers)

    assert response.status_code == 200
    res = response.json()
    assert res["success"] is False
    assert res["decision"] == "DENIED_UNAUTHORIZED"
    mock_instance.refund_payment.assert_not_called()


@patch("app.services.refund_service.RazorpayClient")
def test_5_policy_rejection_against_authoritative_payment(mock_rzp_class, client, valid_payload, valid_headers):
    """5. Verify refund greater than actual payment is rejected against authoritative payment data."""
    mock_instance = MagicMock()
    mock_instance.fetch_payment.return_value = {
        "id": "pay_test_api_123",
        "amount": 10000,  # Actual payment is 10000 paise (100 INR)
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp_class.return_value = mock_instance

    payload = dict(valid_payload)
    payload["refund_amount"] = 15000  # Requested refund 15000 > actual payment 10000

    response = client.post("/api/v1/refunds", json=payload, headers=valid_headers)

    assert response.status_code == 200
    res = response.json()
    assert res["success"] is False
    assert res["decision"] in ["DENIED_POLICY_VIOLATION", "DENIED_TRANSACTION_VERIFICATION_FAILED"]
    mock_instance.refund_payment.assert_not_called()


@patch("app.services.refund_service.RazorpayClient")
def test_6_client_cannot_override_authoritative_payment_amount(mock_rzp_class, client, valid_headers):
    """6. Proves client sending fake authoritative amount in request body cannot override actual Razorpay amount."""
    mock_instance = MagicMock()
    mock_instance.fetch_payment.return_value = {
        "id": "pay_small_500",
        "amount": 500,  # Actual payment is only 500 paise (5 INR)
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp_class.return_value = mock_instance

    payload = {
        "payment_id": "pay_small_500",
        "refund_amount": 2000,  # 2000 > actual payment 500
        "currency": "INR",
        "idempotency_key": "idem_override_test_01",
        "authoritative_payment_amount": 999999  # Attempted client override!
    }

    response = client.post("/api/v1/refunds", json=payload, headers=valid_headers)

    assert response.status_code == 200
    res = response.json()
    assert res["success"] is False
    # Rejection happens because actual payment is 500 paise
    assert res["decision"] in ["DENIED_POLICY_VIOLATION", "DENIED_TRANSACTION_VERIFICATION_FAILED"]
    mock_instance.refund_payment.assert_not_called()


@patch("app.services.refund_service.RazorpayClient")
def test_7_client_cannot_override_authoritative_payment_status(mock_rzp_class, client, valid_headers):
    """7. Proves client cannot override unrefundable payment status ('refunded' / 'failed')."""
    mock_instance = MagicMock()
    mock_instance.fetch_payment.return_value = {
        "id": "pay_already_refunded",
        "amount": 5000,
        "currency": "INR",
        "status": "refunded",  # Authoritative status is 'refunded'
        "amount_refunded": 5000
    }
    mock_rzp_class.return_value = mock_instance

    payload = {
        "payment_id": "pay_already_refunded",
        "refund_amount": 1000,
        "currency": "INR",
        "idempotency_key": "idem_status_test_02",
        "authoritative_payment_status": "captured"  # Attempted client override to 'captured'
    }

    response = client.post("/api/v1/refunds", json=payload, headers=valid_headers)

    assert response.status_code == 200
    res = response.json()
    assert res["success"] is False
    assert res["decision"] == "DENIED_TRANSACTION_VERIFICATION_FAILED"
    mock_instance.refund_payment.assert_not_called()


@patch("app.services.refund_service.RazorpayClient")
def test_8_client_cannot_override_authoritative_currency(mock_rzp_class, client, valid_headers):
    """8. Proves client cannot override authoritative payment currency."""
    mock_instance = MagicMock()
    mock_instance.fetch_payment.return_value = {
        "id": "pay_inr_only",
        "amount": 5000,
        "currency": "INR",  # Authoritative currency is INR
        "status": "captured",
        "amount_refunded": 0
    }
    mock_rzp_class.return_value = mock_instance

    payload = {
        "payment_id": "pay_inr_only",
        "refund_amount": 1000,
        "currency": "USD",  # Mismatch with actual payment currency
        "idempotency_key": "idem_curr_test_03",
        "authoritative_currency": "USD"  # Attempted client override
    }

    response = client.post("/api/v1/refunds", json=payload, headers=valid_headers)

    assert response.status_code == 200
    res = response.json()
    assert res["success"] is False
    assert res["decision"] in ["DENIED_POLICY_VIOLATION", "DENIED_TRANSACTION_VERIFICATION_FAILED"]
    mock_instance.refund_payment.assert_not_called()


@patch("app.services.refund_service.RazorpayClient")
def test_9_razorpay_fetch_failure_prevents_refund(mock_rzp_class, client, valid_payload, valid_headers):
    """9. Verify Razorpay payment lookup failure prevents refund execution."""
    mock_instance = MagicMock()
    mock_instance.fetch_payment.side_effect = RazorpayClientException("Payment not found on Razorpay")
    mock_rzp_class.return_value = mock_instance

    response = client.post("/api/v1/refunds", json=valid_payload, headers=valid_headers)

    assert response.status_code == 200
    res = response.json()
    assert res["success"] is False
    assert res["decision"] == "FAILED_AUTHORITATIVE_FETCH"
    assert "Payment not found" in res["reason"]
    mock_instance.refund_payment.assert_not_called()


@patch("app.services.refund_service.RazorpayClient")
def test_10_duplicate_idempotency_request(mock_rzp_class, client, valid_payload, valid_headers):
    """10. Verify duplicate idempotency request returns completed result without re-executing Razorpay."""
    mock_instance = MagicMock()
    mock_instance.fetch_payment.return_value = {
        "id": "pay_test_api_123",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    mock_instance.refund_payment.return_value = {"id": "rfnd_dup_999", "status": "processed"}
    mock_rzp_class.return_value = mock_instance

    payload = dict(valid_payload)
    payload["idempotency_key"] = "idem_dup_api_key_99"

    res1 = client.post("/api/v1/refunds", json=payload, headers=valid_headers)
    assert res1.status_code == 200
    assert res1.json()["success"] is True

    res2 = client.post("/api/v1/refunds", json=payload, headers=valid_headers)
    assert res2.status_code == 200
    json2 = res2.json()
    assert json2["success"] is True
    assert json2["duplicate"] is True
    assert json2["external_reference"] == "rfnd_dup_999"
    assert mock_instance.refund_payment.call_count == 1
