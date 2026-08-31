import logging
import re
from typing import Dict, Any, Optional
import httpx

from app.config import settings
from app.core.exceptions import RazorpayClientException

logger = logging.getLogger(__name__)

RAZORPAY_BASE_URL = "https://api.razorpay.com/v1"


class RazorpayClient:
    """
    Downstream integration service for Razorpay Test API.
    Isolated client wrapper handling authentication, REST calls, and exception sanitization.
    """

    def __init__(
        self,
        key_id: Optional[str] = None,
        key_secret: Optional[str] = None,
        base_url: str = RAZORPAY_BASE_URL
    ):
        self.key_id = key_id or settings.RAZORPAY_KEY_ID
        self.key_secret = key_secret or settings.RAZORPAY_KEY_SECRET
        self.base_url = base_url

    def _verify_credentials(self) -> None:
        """Ensures Razorpay credentials are present before dispatching HTTP calls."""
        if not self.key_id or not self.key_secret or self.key_id.startswith("rzp_test_placeholder"):
            raise RazorpayClientException(
                message="Razorpay client credentials are not configured.",
                status_code=500
            )

    def _sanitize_message(self, text: str) -> str:
        """Removes any accidental credential leaks from exception string output."""
        sanitized = str(text)
        if self.key_id:
            sanitized = sanitized.replace(self.key_id, "[REDACTED_KEY_ID]")
        if self.key_secret:
            sanitized = sanitized.replace(self.key_secret, "[REDACTED_KEY_SECRET]")
        return sanitized

    def create_order(
        self,
        amount: int,
        currency: str = "INR",
        receipt: Optional[str] = None,
        notes: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Creates a Razorpay Test Mode order.
        amount: int (in smallest currency unit e.g. paise)
        """
        self._verify_credentials()

        url = f"{self.base_url}/orders"
        payload = {
            "amount": amount,
            "currency": currency,
            "receipt": receipt or f"rcpt_{amount}",
            "notes": notes or {}
        }

        try:
            with httpx.Client(timeout=10.0) as client:
                response = client.post(
                    url,
                    json=payload,
                    auth=(self.key_id, self.key_secret)
                )

            if response.status_code >= 400:
                error_desc = "Razorpay API error"
                try:
                    res_json = response.json()
                    error_desc = res_json.get("error", {}).get("description", response.text)
                except Exception:
                    error_desc = response.text

                sanitized_err = self._sanitize_message(error_desc)
                raise RazorpayClientException(
                    message=f"Razorpay order creation failed: {sanitized_err}",
                    status_code=502
                )

            return response.json()

        except httpx.RequestError as exc:
            sanitized_err = self._sanitize_message(str(exc))
            raise RazorpayClientException(
                message=f"Razorpay network communication error: {sanitized_err}",
                status_code=502
            )
        except RazorpayClientException:
            raise
        except Exception as exc:
            sanitized_err = self._sanitize_message(str(exc))
            raise RazorpayClientException(
                message=f"Unexpected Razorpay client error: {sanitized_err}",
                status_code=500
            )

    def fetch_payment(self, payment_id: str) -> Dict[str, Any]:
        """Fetches payment details from Razorpay Test API by payment ID."""
        self._verify_credentials()

        if not payment_id or not str(payment_id).strip():
            raise RazorpayClientException(
                message="Payment ID is required to fetch payment details.",
                status_code=400
            )

        url = f"{self.base_url}/payments/{payment_id.strip()}"

        try:
            with httpx.Client(timeout=10.0) as client:
                response = client.get(
                    url,
                    auth=(self.key_id, self.key_secret)
                )

            if response.status_code >= 400:
                error_desc = "Razorpay API error"
                try:
                    res_json = response.json()
                    error_desc = res_json.get("error", {}).get("description", response.text)
                except Exception:
                    error_desc = response.text

                sanitized_err = self._sanitize_message(error_desc)
                raise RazorpayClientException(
                    message=f"Razorpay payment fetch failed: {sanitized_err}",
                    status_code=502
                )

            return response.json()

        except httpx.RequestError as exc:
            sanitized_err = self._sanitize_message(str(exc))
            raise RazorpayClientException(
                message=f"Razorpay network communication error: {sanitized_err}",
                status_code=502
            )
        except RazorpayClientException:
            raise
        except Exception as exc:
            sanitized_err = self._sanitize_message(str(exc))
            raise RazorpayClientException(
                message=f"Unexpected Razorpay client error: {sanitized_err}",
                status_code=500
            )

    def refund_payment(
        self,
        payment_id: str,
        amount: int,
        idempotency_key: str,
        notes: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Refunds a payment using Razorpay Test Mode API.
        payment_id: str
        amount: int (in smallest currency unit e.g. paise)
        idempotency_key: str (passed in X-Refund-Idempotency header, min 10 alphanumeric/hyphen/underscore chars)
        """
        self._verify_credentials()

        if not payment_id or not str(payment_id).strip():
            raise RazorpayClientException(
                message="Payment ID is required to process refund.",
                status_code=400
            )

        if not isinstance(amount, int) or amount <= 0:
            raise RazorpayClientException(
                message="Refund amount must be a positive integer.",
                status_code=400
            )

        if not idempotency_key or not str(idempotency_key).strip():
            raise RazorpayClientException(
                message="Idempotency key is required for refund operation.",
                status_code=400
            )

        key_str = str(idempotency_key).strip()
        if len(key_str) < 10 or not re.match(r"^[a-zA-Z0-9_-]+$", key_str):
            raise RazorpayClientException(
                message="Idempotency key must be at least 10 alphanumeric characters (hyphens and underscores allowed).",
                status_code=400
            )

        url = f"{self.base_url}/payments/{payment_id.strip()}/refund"
        headers = {
            "X-Refund-Idempotency": key_str
        }
        payload = {
            "amount": amount,
            "notes": notes or {}
        }

        try:
            with httpx.Client(timeout=10.0) as client:
                response = client.post(
                    url,
                    json=payload,
                    headers=headers,
                    auth=(self.key_id, self.key_secret)
                )

            if response.status_code >= 400:
                error_desc = "Razorpay API error"
                try:
                    res_json = response.json()
                    error_desc = res_json.get("error", {}).get("description", response.text)
                except Exception:
                    error_desc = response.text

                sanitized_err = self._sanitize_message(error_desc)
                raise RazorpayClientException(
                    message=f"Razorpay refund failed: {sanitized_err}",
                    status_code=502
                )

            return response.json()

        except httpx.RequestError as exc:
            sanitized_err = self._sanitize_message(str(exc))
            raise RazorpayClientException(
                message=f"Razorpay network communication error: {sanitized_err}",
                status_code=502
            )
        except RazorpayClientException:
            raise
        except Exception as exc:
            sanitized_err = self._sanitize_message(str(exc))
            raise RazorpayClientException(
                message=f"Unexpected Razorpay client error: {sanitized_err}",
                status_code=500
            )
