import uuid
import hashlib
import logging
from typing import Optional, Dict, Any
from dataclasses import dataclass
from sqlalchemy.orm import Session

from app.core.auth import is_authorized, Permission
from app.core.policy import evaluate_refund_policy
from app.core.risk import calculate_refund_risk
from app.core.transaction_state import verify_refund_transaction
from app.core.idempotency import (
    check_and_register_idempotency,
    complete_idempotency_key,
    fail_idempotency_key,
    IdempotencyStatus
)
from app.services.razorpay_client import RazorpayClient
from app.core.exceptions import RazorpayClientException
from app.db.models import AuditLog, Refund, Transaction

logger = logging.getLogger(__name__)


@dataclass
class ProtectedRefundResult:
    success: bool
    decision: str
    risk_score: float
    risk_level: str
    reason: str
    duplicate: bool
    external_reference: Optional[str] = None


def process_protected_refund(
    db: Session,
    agent_role: str,
    agent_id: str,
    payment_id: str,
    refund_amount: int,
    currency: str,
    idempotency_key: str,
    razorpay_client: Optional[RazorpayClient] = None,
    request_id: Optional[str] = None,
    is_repeated_attempt: bool = False,
    has_optional_context: bool = True
) -> ProtectedRefundResult:
    """
    Orchestrates deterministic security pipeline with authoritative payment state protection.
    Fetches authoritative transaction state directly from Razorpay to prevent client/agent tampering.
    """
    client = razorpay_client or RazorpayClient()
    req_id = request_id or str(uuid.uuid4())

    # 1. Compute request hash for idempotency checking
    hash_payload = f"{payment_id}:{refund_amount}:{currency}"
    request_hash = hashlib.sha256(hash_payload.encode("utf-8")).hexdigest()

    # 2. Idempotency Check
    idem_res = check_and_register_idempotency(
        db=db,
        key=idempotency_key,
        operation="create_refund",
        request_hash=request_hash
    )

    if idem_res.is_duplicate:
        return ProtectedRefundResult(
            success=(idem_res.status == IdempotencyStatus.COMPLETED.value),
            decision="APPROVED_IDEMPOTENT_RETRY" if idem_res.status == IdempotencyStatus.COMPLETED.value else "REJECTED_DUPLICATE_IDEMPOTENCY",
            risk_score=0.0,
            risk_level="LOW",
            reason=idem_res.reason,
            duplicate=True,
            external_reference=idem_res.response_reference
        )

    if idem_res.status == IdempotencyStatus.CONFLICT.value:
        return ProtectedRefundResult(
            success=False,
            decision="REJECTED_IDEMPOTENCY_CONFLICT",
            risk_score=0.0,
            risk_level="LOW",
            reason=idem_res.reason,
            duplicate=False,
            external_reference=None
        )

    # 3. Authorization Check
    if not is_authorized(agent_role, Permission.CREATE_REFUND):
        fail_idempotency_key(db, idempotency_key)
        _create_audit_log(
            db=db,
            request_id=req_id,
            actor=agent_id,
            operation="create_refund",
            risk_score=0.0,
            decision="DENIED_UNAUTHORIZED",
            reason=f"Role '{agent_role}' does not have CREATE_REFUND permission."
        )
        return ProtectedRefundResult(
            success=False,
            decision="DENIED_UNAUTHORIZED",
            risk_score=0.0,
            risk_level="LOW",
            reason=f"Role '{agent_role}' is not authorized to create refunds.",
            duplicate=False
        )

    # 4. Fetch Authoritative Payment State from Downstream API (Razorpay)
    try:
        auth_payment = client.fetch_payment(payment_id)
    except Exception as exc:
        fail_idempotency_key(db, idempotency_key)
        err_msg = str(exc)
        _create_audit_log(
            db=db,
            request_id=req_id,
            actor=agent_id,
            operation="create_refund",
            risk_score=0.0,
            decision="FAILED_AUTHORITATIVE_FETCH",
            reason=f"Authoritative payment lookup failed: {err_msg}"
        )
        return ProtectedRefundResult(
            success=False,
            decision="FAILED_AUTHORITATIVE_FETCH",
            risk_score=0.0,
            risk_level="LOW",
            reason=f"Authoritative payment lookup failed: {err_msg}",
            duplicate=False
        )

    # Extract authoritative fields
    auth_payment_id = str(auth_payment.get("id", payment_id)).strip()
    auth_payment_amount = int(auth_payment.get("amount", 0))
    amount_refunded = int(auth_payment.get("amount_refunded", 0))
    auth_refundable_amount = max(0, auth_payment_amount - amount_refunded)
    auth_currency = str(auth_payment.get("currency", "INR")).strip()
    auth_status = str(auth_payment.get("status", "")).strip()

    # 5. Transaction Verification Check using Authoritative State
    ver_res = verify_refund_transaction(
        requested_payment_id=payment_id,
        requested_refund_amount=refund_amount,
        authoritative_payment_id=auth_payment_id,
        authoritative_payment_amount=auth_payment_amount,
        authoritative_refundable_amount=auth_refundable_amount,
        requested_currency=currency,
        authoritative_currency=auth_currency,
        authoritative_payment_status=auth_status,
        requested_original_payment_amount=auth_payment_amount
    )

    if not ver_res.verified:
        fail_idempotency_key(db, idempotency_key)
        _create_audit_log(
            db=db,
            request_id=req_id,
            actor=agent_id,
            operation="create_refund",
            risk_score=0.0,
            decision="DENIED_TRANSACTION_VERIFICATION_FAILED",
            reason=ver_res.reason
        )
        return ProtectedRefundResult(
            success=False,
            decision="DENIED_TRANSACTION_VERIFICATION_FAILED",
            risk_score=0.0,
            risk_level="LOW",
            reason=f"Transaction verification failed: {ver_res.reason}",
            duplicate=False
        )

    # 6. Policy Engine Evaluation using Authoritative State
    pol_res = evaluate_refund_policy(
        refund_amount=refund_amount,
        original_payment_amount=auth_payment_amount,
        refund_currency=currency,
        original_payment_currency=auth_currency,
        payment_status=auth_status
    )

    if not pol_res.allowed:
        fail_idempotency_key(db, idempotency_key)
        _create_audit_log(
            db=db,
            request_id=req_id,
            actor=agent_id,
            operation="create_refund",
            risk_score=0.0,
            decision="DENIED_POLICY_VIOLATION",
            reason=pol_res.reason
        )
        return ProtectedRefundResult(
            success=False,
            decision="DENIED_POLICY_VIOLATION",
            risk_score=0.0,
            risk_level="LOW",
            reason=f"Policy violation: {pol_res.reason}",
            duplicate=False
        )

    # 7. Risk Scoring Engine Assessment using Authoritative State
    risk_res = calculate_refund_risk(
        refund_amount=refund_amount,
        original_payment_amount=auth_payment_amount,
        is_repeated_attempt=is_repeated_attempt,
        has_optional_context=has_optional_context
    )

    # 8. Downstream Razorpay API Execution
    try:
        rzp_refund = client.refund_payment(
            payment_id=payment_id,
            amount=refund_amount,
            idempotency_key=idempotency_key
        )

        refund_ref = rzp_refund.get("id")

        # Mark idempotency as COMPLETED
        complete_idempotency_key(db, key=idempotency_key, response_reference=refund_ref)

        # Audit Log Entry
        _create_audit_log(
            db=db,
            request_id=req_id,
            actor=agent_id,
            operation="create_refund",
            risk_score=float(risk_res.risk_score),
            decision="APPROVED",
            reason="Refund executed successfully via Razorpay Test API."
        )

        return ProtectedRefundResult(
            success=True,
            decision="APPROVED",
            risk_score=float(risk_res.risk_score),
            risk_level=risk_res.risk_level,
            reason="Refund executed successfully.",
            duplicate=False,
            external_reference=refund_ref
        )

    except Exception as exc:
        # Mark idempotency as FAILED
        fail_idempotency_key(db, idempotency_key)

        error_reason = str(exc)
        _create_audit_log(
            db=db,
            request_id=req_id,
            actor=agent_id,
            operation="create_refund",
            risk_score=float(risk_res.risk_score),
            decision="FAILED_RAZORPAY_ERROR",
            reason=error_reason
        )

        return ProtectedRefundResult(
            success=False,
            decision="FAILED_RAZORPAY_ERROR",
            risk_score=float(risk_res.risk_score),
            risk_level=risk_res.risk_level,
            reason=error_reason,
            duplicate=False,
            external_reference=None
        )


def _create_audit_log(
    db: Session,
    request_id: str,
    actor: str,
    operation: str,
    decision: str,
    reason: str,
    risk_score: float = 0.0
) -> AuditLog:
    """Helper creating structured audit record in database."""
    log_entry = AuditLog(
        request_id=request_id,
        actor=actor,
        operation=operation,
        risk_score=risk_score,
        decision=decision,
        reason=reason
    )
    db.add(log_entry)
    db.commit()
    db.refresh(log_entry)
    return log_entry
