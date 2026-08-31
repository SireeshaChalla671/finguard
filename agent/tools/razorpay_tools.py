from typing import Dict, Any, Optional

# Tool Schemas / Definitions for LLM intent parsing
RAZORPAY_TOOL_SCHEMAS = [
    {
        "name": "create_order",
        "description": "Creates a new Razorpay order for a specific amount.",
        "parameters": {
            "type": "object",
            "properties": {
                "amount": {"type": "integer", "description": "Order amount in smallest currency unit (e.g. paise)"},
                "currency": {"type": "string", "default": "INR", "description": "3-letter ISO currency code"}
            },
            "required": ["amount"]
        }
    },
    {
        "name": "fetch_payment",
        "description": "Fetches details of an existing Razorpay payment by payment ID.",
        "parameters": {
            "type": "object",
            "properties": {
                "payment_id": {"type": "string", "description": "Unique Razorpay payment ID (e.g. pay_xxx)"}
            },
            "required": ["payment_id"]
        }
    },
    {
        "name": "refund_payment",
        "description": "Initiates a refund for an existing Razorpay payment.",
        "parameters": {
            "type": "object",
            "properties": {
                "payment_id": {"type": "string", "description": "Unique Razorpay payment ID (e.g. pay_xxx)"},
                "amount": {"type": "integer", "description": "Refund amount in smallest currency unit (e.g. paise)"},
                "currency": {"type": "string", "default": "INR", "description": "3-letter ISO currency code"},
                "idempotency_key": {"type": "string", "description": "Unique idempotency key"}
            },
            "required": ["payment_id", "amount"]
        }
    }
]


def stub_create_order(amount: int, currency: str = "INR") -> Dict[str, Any]:
    """Stubbed execution of create_order."""
    return {
        "status": "success",
        "order_id": "order_stub_mock_123",
        "amount": amount,
        "currency": currency,
        "stubbed": True
    }


def stub_fetch_payment(payment_id: str) -> Dict[str, Any]:
    """Stubbed execution of fetch_payment."""
    return {
        "status": "success",
        "payment_id": payment_id,
        "amount": 10000,
        "currency": "INR",
        "payment_status": "captured",
        "stubbed": True
    }


def stub_refund_payment(payment_id: str, amount: int, currency: str = "INR", idempotency_key: Optional[str] = None) -> Dict[str, Any]:
    """Stubbed execution of refund_payment."""
    return {
        "status": "success",
        "refund_id": "rfnd_stub_mock_456",
        "payment_id": payment_id,
        "amount": amount,
        "currency": currency,
        "idempotency_key": idempotency_key,
        "stubbed": True
    }


RAZORPAY_TOOL_REGISTRY = {
    "create_order": stub_create_order,
    "fetch_payment": stub_fetch_payment,
    "refund_payment": stub_refund_payment
}
