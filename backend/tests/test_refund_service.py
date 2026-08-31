from unittest.mock import MagicMock
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import AuditLog, IdempotencyKey
from app.core.auth import Role
from app.core.exceptions import RazorpayClientException
from app.services.refund_service import process_protected_refund, ProtectedRefundResult
from app.core.idempotency import IdempotencyStatus


@pytest.fixture
def db_session():
    """Fixture providing isolated in-memory SQLite DB session for service testing."""
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def mock_rzp_client():
    """Fixture providing a mocked RazorpayClient instance with authoritative payment data."""
    client = MagicMock()
    client.fetch_payment.return_value = {
        "id": "pay_valid_123",
        "entity": "payment",
        "amount": 10000,
        "currency": "INR",
        "status": "captured",
        "amount_refunded": 0
    }
    client.refund_payment.return_value = {
        "id": "rfnd_test_mock_100",
        "entity": "refund",
        "amount": 2000,
        "currency": "INR",
        "status": "processed"
    }
    return client


def test_valid_refund_calls_razorpay_client(db_session, mock_rzp_client):
    """1. Verify valid refund request fetches authoritative payment and executes Razorpay refund."""
    res = process_protected_refund(
        db=db_session,
        agent_role=Role.SUPPORT_AGENT.value,
        agent_id="agent_007",
        payment_id="pay_valid_123",
        refund_amount=2000,
        currency="INR",
        idempotency_key="idem_valid_key_001",
        razorpay_client=mock_rzp_client,
        request_id="req_test_001"
    )

    assert isinstance(res, ProtectedRefundResult)
    assert res.success is True
    assert res.decision == "APPROVED"
    assert res.external_reference == "rfnd_test_mock_100"
    assert res.duplicate is False
    mock_rzp_client.fetch_payment.assert_called_once_with("pay_valid_123")
    mock_rzp_client.refund_payment.assert_called_once_with(
        payment_id="pay_valid_123",
        amount=2000,
        idempotency_key="idem_valid_key_001"
    )


def test_unauthorized_role_blocks_razorpay_call(db_session, mock_rzp_client):
    """2. Verify READ_ONLY role cannot create refund and Razorpay refund is NOT called."""
    res = process_protected_refund(
        db=db_session,
        agent_role=Role.READ_ONLY.value,
        agent_id="agent_read_only",
        payment_id="pay_valid_123",
        refund_amount=2000,
        currency="INR",
        idempotency_key="idem_unauth_key_002",
        razorpay_client=mock_rzp_client
    )

    assert res.success is False
    assert res.decision == "DENIED_UNAUTHORIZED"
    assert "not authorized" in res.reason
    mock_rzp_client.refund_payment.assert_not_called()


def test_policy_rejection_blocks_razorpay_call(db_session, mock_rzp_client):
    """3. Verify refund exceeding authoritative payment amount fails policy check and Razorpay refund is NOT called."""
    res = process_protected_refund(
        db=db_session,
        agent_role=Role.SUPPORT_AGENT.value,
        agent_id="agent_007",
        payment_id="pay_valid_123",
        refund_amount=15000,  # 15000 > authoritative payment 10000
        currency="INR",
        idempotency_key="idem_policy_key_003",
        razorpay_client=mock_rzp_client
    )

    assert res.success is False
    assert res.decision in ["DENIED_POLICY_VIOLATION", "DENIED_TRANSACTION_VERIFICATION_FAILED"]
    mock_rzp_client.refund_payment.assert_not_called()


def test_transaction_verification_failure_blocks_razorpay_call(db_session, mock_rzp_client):
    """4. Verify status unrefundable ('failed') in authoritative state fails verification and blocks refund."""
    mock_rzp_client.fetch_payment.return_value = {
        "id": "pay_failed_status",
        "amount": 10000,
        "currency": "INR",
        "status": "failed",  # Status is failed
        "amount_refunded": 0
    }

    res = process_protected_refund(
        db=db_session,
        agent_role=Role.SUPPORT_AGENT.value,
        agent_id="agent_007",
        payment_id="pay_failed_status",
        refund_amount=2000,
        currency="INR",
        idempotency_key="idem_verif_key_004",
        razorpay_client=mock_rzp_client
    )

    assert res.success is False
    assert res.decision == "DENIED_TRANSACTION_VERIFICATION_FAILED"
    mock_rzp_client.refund_payment.assert_not_called()


def test_duplicate_idempotency_request_blocks_razorpay_call(db_session, mock_rzp_client):
    """5. Verify duplicate idempotency request returns completed response without re-calling Razorpay."""
    key = "idem_dup_key_005"

    res1 = process_protected_refund(
        db=db_session,
        agent_role=Role.SUPPORT_AGENT.value,
        agent_id="agent_007",
        payment_id="pay_valid_123",
        refund_amount=2000,
        currency="INR",
        idempotency_key=key,
        razorpay_client=mock_rzp_client
    )
    assert res1.success is True

    res2 = process_protected_refund(
        db=db_session,
        agent_role=Role.SUPPORT_AGENT.value,
        agent_id="agent_007",
        payment_id="pay_valid_123",
        refund_amount=2000,
        currency="INR",
        idempotency_key=key,
        razorpay_client=mock_rzp_client
    )

    assert res2.duplicate is True
    assert res2.success is True
    assert res2.external_reference == "rfnd_test_mock_100"
    assert mock_rzp_client.refund_payment.call_count == 1


def test_razorpay_failure_marks_idempotency_failed(db_session, mock_rzp_client):
    """6. Verify Razorpay API failure marks idempotency key status as FAILED in database."""
    key = "idem_fail_key_006"
    mock_rzp_client.refund_payment.side_effect = RazorpayClientException("Simulated Razorpay downstream timeout")

    res = process_protected_refund(
        db=db_session,
        agent_role=Role.SUPPORT_AGENT.value,
        agent_id="agent_007",
        payment_id="pay_valid_123",
        refund_amount=2000,
        currency="INR",
        idempotency_key=key,
        razorpay_client=mock_rzp_client
    )

    assert res.success is False
    assert res.decision == "FAILED_RAZORPAY_ERROR"

    record = db_session.query(IdempotencyKey).filter(IdempotencyKey.key == key).first()
    assert record is not None
    assert record.status == IdempotencyStatus.FAILED.value


def test_successful_razorpay_refund_marks_idempotency_completed(db_session, mock_rzp_client):
    """7. Verify successful Razorpay refund marks idempotency key status as COMPLETED in database."""
    key = "idem_comp_key_007"

    res = process_protected_refund(
        db=db_session,
        agent_role=Role.SUPPORT_AGENT.value,
        agent_id="agent_007",
        payment_id="pay_valid_123",
        refund_amount=2000,
        currency="INR",
        idempotency_key=key,
        razorpay_client=mock_rzp_client
    )

    assert res.success is True
    record = db_session.query(IdempotencyKey).filter(IdempotencyKey.key == key).first()
    assert record is not None
    assert record.status == IdempotencyStatus.COMPLETED.value
    assert record.response_reference == "rfnd_test_mock_100"


def test_audit_log_is_created(db_session, mock_rzp_client):
    """8. Verify AuditLog entry is recorded in database for all decisions."""
    req_id = "req_audit_test_999"

    process_protected_refund(
        db=db_session,
        agent_role=Role.SUPPORT_AGENT.value,
        agent_id="agent_audit_user",
        payment_id="pay_valid_123",
        refund_amount=2000,
        currency="INR",
        idempotency_key="idem_audit_key_008",
        razorpay_client=mock_rzp_client,
        request_id=req_id
    )

    audit_entry = db_session.query(AuditLog).filter(AuditLog.request_id == req_id).first()
    assert audit_entry is not None
    assert audit_entry.actor == "agent_audit_user"
    assert audit_entry.operation == "create_refund"
    assert audit_entry.decision == "APPROVED"
    assert "Razorpay" in audit_entry.reason


def test_razorpay_fetch_failure_blocks_refund(db_session, mock_rzp_client):
    """9. Verify Razorpay payment lookup failure prevents refund execution."""
    mock_rzp_client.fetch_payment.side_effect = RazorpayClientException("Payment ID not found on Razorpay")

    res = process_protected_refund(
        db=db_session,
        agent_role=Role.SUPPORT_AGENT.value,
        agent_id="agent_007",
        payment_id="pay_nonexistent_999",
        refund_amount=2000,
        currency="INR",
        idempotency_key="idem_fetch_fail_009",
        razorpay_client=mock_rzp_client
    )

    assert res.success is False
    assert res.decision == "FAILED_AUTHORITATIVE_FETCH"
    assert "Payment ID not found" in res.reason
    mock_rzp_client.refund_payment.assert_not_called()
