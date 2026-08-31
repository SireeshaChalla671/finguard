import hmac
import hashlib
import json
import logging
from typing import Optional, Dict, Any
from dataclasses import dataclass
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.config import settings
from app.db.models import WebhookEvent, utc_now

logger = logging.getLogger(__name__)


@dataclass
class WebhookVerificationResult:
    valid_signature: bool
    duplicate: bool
    event_id: Optional[str]
    reason: str


def compute_webhook_signature(raw_body: bytes, secret: str) -> str:
    """Computes HMAC SHA256 hex digest signature for raw webhook body."""
    return hmac.new(
        secret.encode("utf-8"),
        raw_body,
        hashlib.sha256
    ).hexdigest()


def verify_and_deduplicate_webhook(
    raw_body: bytes,
    signature: Optional[str],
    db: Optional[Session] = None,
    secret: Optional[str] = None
) -> WebhookVerificationResult:
    """
    Verifies Razorpay HMAC-SHA256 webhook signature against raw request body
    and checks database for duplicate event IDs.
    Does not leak secrets.
    """
    webhook_secret = secret or settings.RAZORPAY_WEBHOOK_SECRET

    if not webhook_secret or webhook_secret.startswith("rzp_sec_placeholder"):
        return WebhookVerificationResult(
            valid_signature=False,
            duplicate=False,
            event_id=None,
            reason="Webhook secret is not configured in environment."
        )

    if not signature or not signature.strip():
        return WebhookVerificationResult(
            valid_signature=False,
            duplicate=False,
            event_id=None,
            reason="Missing X-Razorpay-Signature header."
        )

    # Calculate expected HMAC-SHA256 signature
    expected_signature = compute_webhook_signature(raw_body, webhook_secret)

    # Constant-time comparison to prevent timing attacks
    if not hmac.compare_digest(expected_signature, signature.strip()):
        return WebhookVerificationResult(
            valid_signature=False,
            duplicate=False,
            event_id=None,
            reason="Invalid Razorpay webhook signature."
        )

    # Parse JSON payload to extract event_id
    try:
        payload: Dict[str, Any] = json.loads(raw_body.decode("utf-8"))
    except Exception:
        return WebhookVerificationResult(
            valid_signature=True,
            duplicate=False,
            event_id=None,
            reason="Invalid JSON body format in webhook payload."
        )

    # Extract event ID (Razorpay format can be 'event_id' or 'id')
    event_id = payload.get("event_id") or payload.get("id")
    if not event_id or not str(event_id).strip():
        return WebhookVerificationResult(
            valid_signature=True,
            duplicate=False,
            event_id=None,
            reason="Missing event ID in webhook payload."
        )

    event_id_str = str(event_id).strip()

    # Deduplication check against DB if session provided
    duplicate = False
    if db is not None:
        existing = db.query(WebhookEvent).filter(WebhookEvent.event_id == event_id_str).first()
        if existing is not None:
            duplicate = True
            return WebhookVerificationResult(
                valid_signature=True,
                duplicate=True,
                event_id=event_id_str,
                reason="Duplicate webhook event ID detected."
            )

    return WebhookVerificationResult(
        valid_signature=True,
        duplicate=duplicate,
        event_id=event_id_str,
        reason="Webhook signature verified successfully."
    )


def record_webhook_event(
    db: Session,
    event_id: str,
    event_type: str,
    raw_body: bytes
) -> Optional[WebhookEvent]:
    """Records a verified webhook event into the database for audit/deduplication."""
    existing = db.query(WebhookEvent).filter(WebhookEvent.event_id == event_id).first()
    if existing:
        return existing

    payload_hash = hashlib.sha256(raw_body).hexdigest()

    record = WebhookEvent(
        event_id=event_id,
        event_type=event_type,
        payload_hash=payload_hash,
        status="processed",
        processed_at=utc_now()
    )
    try:
        db.add(record)
        db.commit()
        db.refresh(record)
        return record
    except IntegrityError:
        db.rollback()
        return db.query(WebhookEvent).filter(WebhookEvent.event_id == event_id).first()
