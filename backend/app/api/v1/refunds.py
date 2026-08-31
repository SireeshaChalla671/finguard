import re
import logging
from typing import Optional
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.core.auth import get_current_agent, AgentIdentity
from app.db.database import get_db
from app.services.refund_service import process_protected_refund, ProtectedRefundResult

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Protected Refund API"])


class RefundRequest(BaseModel):
    payment_id: str = Field(..., min_length=1, description="Razorpay Payment ID")
    refund_amount: int = Field(..., gt=0, description="Refund amount in smallest currency unit e.g. paise")
    currency: str = Field(default="INR", description="Currency code e.g. INR")
    idempotency_key: str = Field(..., description="Unique idempotency key (min 10 chars, alphanumeric/hyphen/underscore)")
    is_repeated_attempt: bool = Field(default=False)
    has_optional_context: bool = Field(default=True)

    @field_validator("idempotency_key")
    @classmethod
    def validate_idempotency_key_format(cls, v: str) -> str:
        key_str = v.strip()
        if len(key_str) < 10 or not re.match(r"^[a-zA-Z0-9_-]+$", key_str):
            raise ValueError("Idempotency key must be at least 10 alphanumeric characters (hyphens and underscores allowed).")
        return key_str


class RefundResponse(BaseModel):
    success: bool
    decision: str
    risk_score: float
    risk_level: str
    reason: str
    duplicate: bool
    external_reference: Optional[str] = None


@router.post("/refunds", response_model=RefundResponse, status_code=status.HTTP_200_OK)
def create_protected_refund(
    request_data: RefundRequest,
    current_agent: AgentIdentity = Depends(get_current_agent),
    db: Session = Depends(get_db)
):
    """
    POST /api/v1/refunds
    Protected refund API endpoint enforcing FinGuard security orchestration.
    Obtains authenticated identity from X-Agent-ID and X-Agent-Role headers.
    Authoritative payment state is fetched directly from Razorpay to prevent client/agent tampering.
    """
    result: ProtectedRefundResult = process_protected_refund(
        db=db,
        agent_role=current_agent.role.value,
        agent_id=current_agent.agent_id,
        payment_id=request_data.payment_id,
        refund_amount=request_data.refund_amount,
        currency=request_data.currency,
        idempotency_key=request_data.idempotency_key,
        is_repeated_attempt=request_data.is_repeated_attempt,
        has_optional_context=request_data.has_optional_context
    )

    return RefundResponse(
        success=result.success,
        decision=result.decision,
        risk_score=result.risk_score,
        risk_level=result.risk_level,
        reason=result.reason,
        duplicate=result.duplicate,
        external_reference=result.external_reference
    )
