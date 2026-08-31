import os
import pytest
from app.config import settings
from app.services.razorpay_client import RazorpayClient


def is_credentials_configured() -> bool:
    """Helper checking whether real Razorpay Test Mode credentials exist in environment."""
    key_id = os.getenv("RAZORPAY_KEY_ID") or settings.RAZORPAY_KEY_ID
    key_secret = os.getenv("RAZORPAY_KEY_SECRET") or settings.RAZORPAY_KEY_SECRET
    if not key_id or not key_secret:
        return False
    if key_id.startswith("rzp_test_placeholder") or "placeholder" in key_secret:
        return False
    return True


@pytest.mark.integration
@pytest.mark.skipif(
    not is_credentials_configured(),
    reason="Razorpay Test Mode credentials (RAZORPAY_KEY_ID & RAZORPAY_KEY_SECRET) are not configured in environment."
)
def test_razorpay_live_test_mode_order_creation():
    """
    Integration test connecting to live Razorpay Test API.
    Skips cleanly if credentials are missing or default placeholders.
    """
    client = RazorpayClient()
    order = client.create_order(amount=100, currency="INR")  # 100 paise = ₹1.00

    assert "id" in order
    assert str(order["id"]).startswith("order_")
    assert order["amount"] == 100
    assert order["status"] == "created"

    # Print only safe identifiers (Order ID & Status) - NEVER print secrets
    print(f"\n[Razorpay Test API] Successfully created test order: ID={order['id']}, Status={order['status']}")
