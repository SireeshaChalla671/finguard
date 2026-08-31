from enum import Enum
from typing import Optional
from dataclasses import dataclass
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.db.models import IdempotencyKey


class IdempotencyStatus(str, Enum):
    NEW = "NEW"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CONFLICT = "CONFLICT"


@dataclass
class IdempotencyCheckResult:
    status: str
    is_duplicate: bool
    response_reference: Optional[str]
    reason: str


def check_and_register_idempotency(
    db: Session,
    key: str,
    operation: str,
    request_hash: str
) -> IdempotencyCheckResult:
    """
    Checks if an idempotency key exists and evaluates payload hash consistency.
    Registers new keys in PROCESSING state and handles duplicate or conflicting retries.
    """
    if not key or not key.strip():
        return IdempotencyCheckResult(
            status=IdempotencyStatus.FAILED.value,
            is_duplicate=False,
            response_reference=None,
            reason="Invalid or empty idempotency key provided."
        )

    existing = db.query(IdempotencyKey).filter(IdempotencyKey.key == key).first()

    if existing is None:
        new_record = IdempotencyKey(
            key=key,
            operation=operation,
            request_hash=request_hash,
            status=IdempotencyStatus.PROCESSING.value
        )
        try:
            db.add(new_record)
            db.commit()
            db.refresh(new_record)
            return IdempotencyCheckResult(
                status=IdempotencyStatus.PROCESSING.value,
                is_duplicate=False,
                response_reference=None,
                reason="New idempotency key registered."
            )
        except IntegrityError:
            db.rollback()
            existing = db.query(IdempotencyKey).filter(IdempotencyKey.key == key).first()

    if existing is not None:
        if existing.request_hash == request_hash:
            return IdempotencyCheckResult(
                status=existing.status,
                is_duplicate=True,
                response_reference=existing.response_reference,
                reason="Duplicate request detected with matching idempotency key."
            )
        else:
            return IdempotencyCheckResult(
                status=IdempotencyStatus.CONFLICT.value,
                is_duplicate=False,
                response_reference=None,
                reason="Idempotency key reused with different request payload hash."
            )

    return IdempotencyCheckResult(
        status=IdempotencyStatus.FAILED.value,
        is_duplicate=False,
        response_reference=None,
        reason="Unable to resolve idempotency key status."
    )


def complete_idempotency_key(
    db: Session,
    key: str,
    response_reference: str
) -> Optional[IdempotencyKey]:
    """Updates idempotency key status to COMPLETED and stores response reference."""
    record = db.query(IdempotencyKey).filter(IdempotencyKey.key == key).first()
    if record:
        record.status = IdempotencyStatus.COMPLETED.value
        record.response_reference = response_reference
        db.commit()
        db.refresh(record)
    return record


def fail_idempotency_key(
    db: Session,
    key: str
) -> Optional[IdempotencyKey]:
    """Updates idempotency key status to FAILED."""
    record = db.query(IdempotencyKey).filter(IdempotencyKey.key == key).first()
    if record:
        record.status = IdempotencyStatus.FAILED.value
        db.commit()
        db.refresh(record)
    return record
