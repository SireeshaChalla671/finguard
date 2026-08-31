import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError
from app.db.database import Base
from app.db.models import (
    Transaction,
    Refund,
    WebhookEvent,
    IdempotencyKey,
    AuditLog
)

@pytest.fixture
def db_session():
    """Fixture to provide a fresh, isolated in-memory SQLite database session for model testing."""
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


def test_create_transaction(db_session):
    """1. Verify Transaction can be created with integer amount and default status."""
    tx = Transaction(
        amount=5000,  # 5000 paise = 50.00 INR
        currency="INR",
        razorpay_order_id="order_12345",
        status="created"
    )
    db_session.add(tx)
    db_session.commit()
    db_session.refresh(tx)

    assert tx.id is not None
    assert tx.amount == 5000
    assert isinstance(tx.amount, int)
    assert tx.currency == "INR"
    assert tx.status == "created"
    assert tx.created_at is not None


def test_refund_references_transaction(db_session):
    """2. Verify Refund can reference a Transaction and back-populates relationship."""
    tx = Transaction(amount=10000, currency="INR", status="paid")
    db_session.add(tx)
    db_session.commit()

    refund = Refund(
        transaction_id=tx.id,
        amount=2000,
        status="processed",
        idempotency_key="ref_idem_001"
    )
    db_session.add(refund)
    db_session.commit()

    db_session.refresh(tx)
    assert len(tx.refunds) == 1
    assert tx.refunds[0].amount == 2000
    assert tx.refunds[0].transaction.id == tx.id


def test_duplicate_webhook_event_id_rejected(db_session):
    """3. Verify duplicate WebhookEvent.event_id is rejected by unique constraint."""
    evt1 = WebhookEvent(
        event_id="evt_test_001",
        event_type="payment.captured",
        payload_hash="hash123",
        status="received"
    )
    db_session.add(evt1)
    db_session.commit()

    evt2 = WebhookEvent(
        event_id="evt_test_001",  # Duplicate event_id
        event_type="payment.captured",
        payload_hash="hash456",
        status="received"
    )
    db_session.add(evt2)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_duplicate_idempotency_key_rejected(db_session):
    """4. Verify duplicate IdempotencyKey.key is rejected by unique constraint."""
    key1 = IdempotencyKey(
        key="idem_key_unique_100",
        operation="create_order",
        request_hash="reqhash111",
        status="processing"
    )
    db_session.add(key1)
    db_session.commit()

    key2 = IdempotencyKey(
        key="idem_key_unique_100",  # Duplicate key
        operation="create_order",
        request_hash="reqhash222",
        status="completed"
    )
    db_session.add(key2)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_financial_amounts_stored_as_integers(db_session):
    """5. Verify financial amounts are stored as integers, not floating-point values."""
    tx = Transaction(amount=1999, currency="INR")
    db_session.add(tx)
    db_session.flush()

    refund = Refund(transaction_id=tx.id, amount=500)
    db_session.add(refund)
    db_session.commit()

    assert isinstance(tx.amount, int)
    assert not isinstance(tx.amount, float)
    assert isinstance(refund.amount, int)
    assert not isinstance(refund.amount, float)


def test_audit_log_stores_decision_and_risk_score(db_session):
    """6. Verify AuditLog can store a policy decision and risk score."""
    log_entry = AuditLog(
        request_id="req_xyz_789",
        actor="ai_financial_agent",
        operation="refund_payment",
        tool_name="finguard_refund_tool",
        input_hash="a1b2c3d4e5f6",
        risk_score=0.12,
        decision="ALLOW",
        reason="Refund amount within standard policy threshold"
    )
    db_session.add(log_entry)
    db_session.commit()
    db_session.refresh(log_entry)

    assert log_entry.id is not None
    assert log_entry.request_id == "req_xyz_789"
    assert log_entry.actor == "ai_financial_agent"
    assert log_entry.risk_score == 0.12
    assert log_entry.decision == "ALLOW"
    assert log_entry.reason == "Refund amount within standard policy threshold"
