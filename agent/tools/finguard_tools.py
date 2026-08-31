import uuid
import logging
from typing import Dict, Any, Optional
import requests

logger = logging.getLogger(__name__)

FINGUARD_REFUND_TOOL_SCHEMA = {
    "name": "protected_refund_payment",
    "description": "Executes a refund request via the FinGuard Security Gateway.",
    "parameters": {
        "type": "object",
        "properties": {
            "payment_id": {
                "type": "string",
                "description": "Razorpay Payment ID to be refunded"
            },
            "refund_amount": {
                "type": "integer",
                "description": "Refund amount in smallest currency unit e.g. paise"
            },
            "currency": {
                "type": "string",
                "default": "INR",
                "description": "3-letter currency code"
            },
            "idempotency_key": {
                "type": "string",
                "description": "Unique idempotency key for safely retrying the operation"
            }
        },
        "required": ["payment_id", "refund_amount", "idempotency_key"]
    }
}


def invoke_finguard_refund(
    payment_id: str,
    refund_amount: int,
    idempotency_key: str,
    currency: str = "INR",
    gateway_url: str = "http://localhost:8000/api/v1/refunds",
    agent_id: str = "protected_agent_001",
    agent_role: str = "SUPPORT_AGENT",
    http_client: Optional[Any] = None
) -> Dict[str, Any]:
    """
    Sends refund request to FinGuard Security Gateway POST /api/v1/refunds endpoint.
    Transmits agent identity via headers (X-Agent-ID, X-Agent-Role).
    """
    payload = {
        "payment_id": payment_id,
        "refund_amount": refund_amount,
        "currency": currency,
        "idempotency_key": idempotency_key
    }

    headers = {
        "X-Agent-ID": agent_id,
        "X-Agent-Role": agent_role,
        "Content-Type": "application/json"
    }

    if http_client:
        try:
            response = http_client.post(gateway_url, json=payload, headers=headers)
            return response.json()
        except Exception as exc:
            return {
                "success": False,
                "decision": "GATEWAY_CONNECTION_ERROR",
                "risk_score": 0.0,
                "risk_level": "LOW",
                "reason": f"Failed to connect to FinGuard Gateway: {str(exc)}",
                "duplicate": False,
                "external_reference": None
            }

    try:
        response = requests.post(gateway_url, json=payload, headers=headers, timeout=10.0)
        return response.json()
    except Exception as exc:
        return {
            "success": False,
            "decision": "GATEWAY_CONNECTION_ERROR",
            "risk_score": 0.0,
            "risk_level": "LOW",
            "reason": f"Failed to connect to FinGuard Gateway: {str(exc)}",
            "duplicate": False,
            "external_reference": None
        }
