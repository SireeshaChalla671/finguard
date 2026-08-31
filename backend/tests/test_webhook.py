import json
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.core.webhook import (
    compute_webhook_signature,
    verify_and_deduplicate_webhook,
    record_webhook_event,
    WebhookVerificationResult
)

TEST_SECRET = "super_secret_webhook_key_12345"


@pytest.fixture
def db_session():
    """Fixture providing isolated in-memory SQLite DB session for webhook deduplication testing."""
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


def test_valid_webhook_signature(db_session):
    """1. Verify valid signature passes verification."""
    payload = {"event_id": "evt_test_001", "event": "payment.captured"}
    raw_body = json.dumps(payload).encode("utf-8")
    sig = compute_webhook_signature(raw_body, TEST_SECRET)

    res = verify_and_deduplicate_webhook(
        raw_body=raw_body,
        signature=sig,
        db=db_session,
        secret=TEST_SECRET
    )
    assert isinstance(res, WebhookVerificationResult)
    assert res.valid_signature is True
    assert res.duplicate is False
    assert res.event_id == "evt_test_001"
    assert "verified successfully" in res.reason


def test_invalid_webhook_signature(db_session):
    """2. Verify invalid signature is rejected."""
    payload = {"event_id": "evt_test_002", "event": "payment.captured"}
    raw_body = json.dumps(payload).encode("utf-8")
    bad_sig = "invalid_signature_hash_99999999999999999999999999999999"

    res = verify_and_deduplicate_webhook(
        raw_body=raw_body,
        signature=bad_sig,
        db=db_session,
        secret=TEST_SECRET
    )
    assert res.valid_signature is False
    assert res.duplicate is False
    assert res.event_id is None
    assert "Invalid Razorpay webhook signature" in res.reason


def test_missing_webhook_signature(db_session):
    """3. Verify missing signature header is rejected."""
    raw_body = b'{"event_id": "evt_test_003"}'

    res = verify_and_deduplicate_webhook(
        raw_body=raw_body,
        signature=None,
        db=db_session,
        secret=TEST_SECRET
    )
    assert res.valid_signature is False
    assert "Missing X-Razorpay-Signature header" in res.reason


def test_duplicate_event_id_detected(db_session):
    """4. Verify duplicate event ID is detected when recorded in database."""
    payload = {"event_id": "evt_duplicate_004", "event": "refund.created"}
    raw_body = json.dumps(payload).encode("utf-8")
    sig = compute_webhook_signature(raw_body, TEST_SECRET)

    # Record event in DB
    record_webhook_event(db_session, event_id="evt_duplicate_004", event_type="refund.created", raw_body=raw_body)

    # Verify same webhook request
    res = verify_and_deduplicate_webhook(
        raw_body=raw_body,
        signature=sig,
        db=db_session,
        secret=TEST_SECRET
    )
    assert res.valid_signature is True
    assert res.duplicate is True
    assert res.event_id == "evt_duplicate_004"
    assert "Duplicate webhook event ID detected" in res.reason


def test_new_event_id_accepted(db_session):
    """5. Verify new event ID is flagged as not duplicate."""
    payload = {"event_id": "evt_new_005", "event": "payment.captured"}
    raw_body = json.dumps(payload).encode("utf-8")
    sig = compute_webhook_signature(raw_body, TEST_SECRET)

    res = verify_and_deduplicate_webhook(
        raw_body=raw_body,
        signature=sig,
        db=db_session,
        secret=TEST_SECRET
    )
    assert res.valid_signature is True
    assert res.duplicate is False
    assert res.event_id == "evt_new_005"


def test_missing_event_id_in_payload(db_session):
    """6. Verify payload without event_id returns missing event ID reason."""
    payload = {"amount": 5000, "status": "captured"}  # missing 'event_id'
    raw_body = json.dumps(payload).encode("utf-8")
    sig = compute_webhook_signature(raw_body, TEST_SECRET)

    res = verify_and_deduplicate_webhook(
        raw_body=raw_body,
        signature=sig,
        db=db_session,
        secret=TEST_SECRET
    )
    assert res.valid_signature is True
    assert res.duplicate is False
    assert res.event_id is None
    assert "Missing event ID" in res.reason


def test_webhook_secret_not_exposed_in_errors(db_session):
    """7. Verify secret is never exposed in reasons or exception outputs."""
    raw_body = b'{"event_id": "evt_test_secret"}'
    res = verify_and_deduplicate_webhook(
        raw_body=raw_body,
        signature="bad_sig",
        db=db_session,
        secret=TEST_SECRET
    )
    assert TEST_SECRET not in res.reason
    assert "super_secret" not in res.reason
