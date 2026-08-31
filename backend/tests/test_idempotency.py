import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db.database import Base
from app.core.idempotency import (
    check_and_register_idempotency,
    complete_idempotency_key,
    fail_idempotency_key,
    IdempotencyStatus,
    IdempotencyCheckResult
)


@pytest.fixture
def db_session():
    """Fixture providing isolated in-memory SQLite DB session for idempotency testing."""
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


def test_new_key_accepted(db_session):
    """1. Verify new idempotency key is registered with status PROCESSING."""
    res = check_and_register_idempotency(
        db=db_session,
        key="idem_key_001",
        operation="create_refund",
        request_hash="hash_abc_123"
    )
    assert isinstance(res, IdempotencyCheckResult)
    assert res.status == IdempotencyStatus.PROCESSING.value
    assert res.is_duplicate is False
    assert res.response_reference is None
    assert "New idempotency key registered" in res.reason


def test_same_key_same_request_detected_as_duplicate(db_session):
    """2. Verify same key + same request hash is detected as duplicate."""
    # First call
    check_and_register_idempotency(
        db=db_session,
        key="idem_key_002",
        operation="create_refund",
        request_hash="hash_abc_123"
    )
    # Retry call with identical key & request hash
    retry_res = check_and_register_idempotency(
        db=db_session,
        key="idem_key_002",
        operation="create_refund",
        request_hash="hash_abc_123"
    )
    assert retry_res.is_duplicate is True
    assert retry_res.status == IdempotencyStatus.PROCESSING.value
    assert "Duplicate request detected" in retry_res.reason


def test_same_key_different_request_rejected(db_session):
    """3. Verify same key + different request hash returns CONFLICT status."""
    # First call
    check_and_register_idempotency(
        db=db_session,
        key="idem_key_003",
        operation="create_refund",
        request_hash="hash_original_111"
    )
    # Conflicting call with different request hash
    conflict_res = check_and_register_idempotency(
        db=db_session,
        key="idem_key_003",
        operation="create_refund",
        request_hash="hash_DIFFERENT_222"
    )
    assert conflict_res.is_duplicate is False
    assert conflict_res.status == IdempotencyStatus.CONFLICT.value
    assert "different request payload hash" in conflict_res.reason


def test_completed_request_returns_response_reference(db_session):
    """4. Verify completed request returns its stored response reference on duplicate retry."""
    key = "idem_key_004"
    hash_val = "hash_444"
    
    # Register & Complete
    check_and_register_idempotency(db=db_session, key=key, operation="create_refund", request_hash=hash_val)
    complete_idempotency_key(db=db_session, key=key, response_reference="rfnd_rzp_ref_999")

    # Retry call
    retry_res = check_and_register_idempotency(db=db_session, key=key, operation="create_refund", request_hash=hash_val)
    assert retry_res.is_duplicate is True
    assert retry_res.status == IdempotencyStatus.COMPLETED.value
    assert retry_res.response_reference == "rfnd_rzp_ref_999"


def test_failed_request_has_expected_state(db_session):
    """5. Verify failed request is transitioned to FAILED status."""
    key = "idem_key_005"
    hash_val = "hash_555"

    check_and_register_idempotency(db=db_session, key=key, operation="create_refund", request_hash=hash_val)
    fail_record = fail_idempotency_key(db=db_session, key=key)
    
    assert fail_record is not None
    assert fail_record.status == IdempotencyStatus.FAILED.value

    # Subsequent retry sees FAILED status
    retry_res = check_and_register_idempotency(db=db_session, key=key, operation="create_refund", request_hash=hash_val)
    assert retry_res.is_duplicate is True
    assert retry_res.status == IdempotencyStatus.FAILED.value


def test_different_keys_are_independent(db_session):
    """6. Verify independent idempotency keys do not interfere with each other."""
    res1 = check_and_register_idempotency(db=db_session, key="key_A", operation="op", request_hash="h1")
    res2 = check_and_register_idempotency(db=db_session, key="key_B", operation="op", request_hash="h2")

    assert res1.is_duplicate is False
    assert res2.is_duplicate is False
    assert res1.status == IdempotencyStatus.PROCESSING.value
    assert res2.status == IdempotencyStatus.PROCESSING.value
