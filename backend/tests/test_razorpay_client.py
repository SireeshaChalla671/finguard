from unittest.mock import MagicMock, patch
import pytest
import httpx

from app.services.razorpay_client import RazorpayClient
from app.core.exceptions import RazorpayClientException


@pytest.fixture
def mock_client():
    """Provides a RazorpayClient with test credentials."""
    return RazorpayClient(key_id="rzp_test_valid_key", key_secret="valid_secret_12345")


@patch("httpx.Client")
def test_successful_order_creation(mock_httpx_client, mock_client):
    """1. Verify successful order creation using mocked HTTP response."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "id": "order_test_999",
        "entity": "order",
        "amount": 5000,
        "currency": "INR",
        "status": "created"
    }

    mock_instance = MagicMock()
    mock_instance.post.return_value = mock_response
    mock_httpx_client.return_value.__enter__.return_value = mock_instance

    result = mock_client.create_order(amount=5000, currency="INR")

    assert result["id"] == "order_test_999"
    assert result["amount"] == 5000
    assert result["status"] == "created"
    mock_instance.post.assert_called_once()


@patch("httpx.Client")
def test_successful_payment_fetch(mock_httpx_client, mock_client):
    """2. Verify successful payment fetch using mocked HTTP response."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "id": "pay_test_888",
        "entity": "payment",
        "amount": 5000,
        "currency": "INR",
        "status": "captured"
    }

    mock_instance = MagicMock()
    mock_instance.get.return_value = mock_response
    mock_httpx_client.return_value.__enter__.return_value = mock_instance

    result = mock_client.fetch_payment("pay_test_888")

    assert result["id"] == "pay_test_888"
    assert result["status"] == "captured"
    mock_instance.get.assert_called_once()


@patch("httpx.Client")
def test_razorpay_api_failure(mock_httpx_client, mock_client):
    """3. Verify HTTP 400 error from Razorpay is converted into RazorpayClientException."""
    mock_response = MagicMock()
    mock_response.status_code = 400
    mock_response.json.return_value = {
        "error": {
            "code": "BAD_REQUEST_ERROR",
            "description": "Amount must be at least 100 paise"
        }
    }

    mock_instance = MagicMock()
    mock_instance.post.return_value = mock_response
    mock_httpx_client.return_value.__enter__.return_value = mock_instance

    with pytest.raises(RazorpayClientException) as exc_info:
        mock_client.create_order(amount=50)

    assert "Amount must be at least 100 paise" in str(exc_info.value)
    assert exc_info.value.status_code == 502


def test_missing_credentials_configuration():
    """4. Verify RazorpayClient raises RazorpayClientException when credentials are missing or default placeholders."""
    client_missing = RazorpayClient(key_id=None, key_secret=None)
    with pytest.raises(RazorpayClientException) as exc_info:
        client_missing.create_order(amount=1000)
    assert "credentials are not configured" in str(exc_info.value)

    client_placeholder = RazorpayClient(key_id="rzp_test_placeholder", key_secret="placeholder_secret")
    with pytest.raises(RazorpayClientException) as exc_info:
        client_placeholder.fetch_payment("pay_123")
    assert "credentials are not configured" in str(exc_info.value)


@patch("httpx.Client")
def test_credentials_not_included_in_error_messages(mock_httpx_client):
    """5. Verify secret credentials are never leaked in exception messages."""
    secret_key = "SECRET_SUPER_CONFIDENTIAL_KEY_999"
    key_id = "rzp_test_key_111"
    client = RazorpayClient(key_id=key_id, key_secret=secret_key)

    mock_instance = MagicMock()
    mock_instance.post.side_effect = httpx.RequestError(f"Connection failed to auth ({key_id}:{secret_key})")
    mock_httpx_client.return_value.__enter__.return_value = mock_instance

    with pytest.raises(RazorpayClientException) as exc_info:
        client.create_order(amount=5000)

    error_msg = str(exc_info.value)
    assert secret_key not in error_msg
    assert key_id not in error_msg
    assert "[REDACTED_KEY_SECRET]" in error_msg


# --- Refund Payment Tests ---

@patch("httpx.Client")
def test_successful_refund_payment(mock_httpx_client, mock_client):
    """6. Verify successful refund payment using mocked HTTP response and X-Refund-Idempotency header."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "id": "rfnd_test_111",
        "entity": "refund",
        "payment_id": "pay_test_888",
        "amount": 2000,
        "currency": "INR",
        "status": "processed"
    }

    mock_instance = MagicMock()
    mock_instance.post.return_value = mock_response
    mock_httpx_client.return_value.__enter__.return_value = mock_instance

    result = mock_client.refund_payment(
        payment_id="pay_test_888",
        amount=2000,
        idempotency_key="idem_rfnd_999"
    )

    assert result["id"] == "rfnd_test_111"
    assert result["amount"] == 2000
    assert result["status"] == "processed"
    mock_instance.post.assert_called_once()

    # Verify X-Refund-Idempotency header was passed
    call_kwargs = mock_instance.post.call_args.kwargs
    assert "headers" in call_kwargs
    assert call_kwargs["headers"]["X-Refund-Idempotency"] == "idem_rfnd_999"


@patch("httpx.Client")
def test_refund_razorpay_api_failure(mock_httpx_client, mock_client):
    """7. Verify HTTP error during refund is converted to RazorpayClientException."""
    mock_response = MagicMock()
    mock_response.status_code = 400
    mock_response.json.return_value = {
        "error": {
            "code": "BAD_REQUEST_ERROR",
            "description": "Payment has already been fully refunded"
        }
    }

    mock_instance = MagicMock()
    mock_instance.post.return_value = mock_response
    mock_httpx_client.return_value.__enter__.return_value = mock_instance

    with pytest.raises(RazorpayClientException) as exc_info:
        mock_client.refund_payment("pay_123", 2000, "idem_key_00001")

    assert "Payment has already been fully refunded" in str(exc_info.value)
    assert exc_info.value.status_code == 502


def test_refund_missing_payment_id(mock_client):
    """8. Verify refund with empty payment ID raises RazorpayClientException."""
    with pytest.raises(RazorpayClientException) as exc_info:
        mock_client.refund_payment("", 2000, "idem_key_00001")
    assert "Payment ID is required" in str(exc_info.value)
    assert exc_info.value.status_code == 400


def test_refund_invalid_amount(mock_client):
    """9. Verify refund with non-positive amount raises RazorpayClientException."""
    with pytest.raises(RazorpayClientException) as exc_info:
        mock_client.refund_payment("pay_123", 0, "idem_key_00001")
    assert "positive integer" in str(exc_info.value)
    assert exc_info.value.status_code == 400

    with pytest.raises(RazorpayClientException) as exc_info:
        mock_client.refund_payment("pay_123", -500, "idem_key_00001")
    assert "positive integer" in str(exc_info.value)


def test_refund_missing_idempotency_key(mock_client):
    """10. Verify refund with missing idempotency key raises RazorpayClientException."""
    with pytest.raises(RazorpayClientException) as exc_info:
        mock_client.refund_payment("pay_123", 2000, "")
    assert "Idempotency key is required" in str(exc_info.value)
    assert exc_info.value.status_code == 400


def test_refund_invalid_idempotency_key_format(mock_client):
    """11. Verify refund with idempotency key < 10 chars or invalid characters raises RazorpayClientException."""
    # Too short (< 10 chars)
    with pytest.raises(RazorpayClientException) as exc_info:
        mock_client.refund_payment("pay_123", 2000, "short_key")
    assert "at least 10 alphanumeric characters" in str(exc_info.value)
    assert exc_info.value.status_code == 400

    # Invalid special characters
    with pytest.raises(RazorpayClientException) as exc_info:
        mock_client.refund_payment("pay_123", 2000, "idem_key_123!@#$")
    assert "at least 10 alphanumeric characters" in str(exc_info.value)
    assert exc_info.value.status_code == 400


@patch("httpx.Client")
def test_refund_credentials_redacted_on_error(mock_httpx_client):
    """12. Verify credentials are redacted on refund network error."""
    secret_key = "CONFIDENTIAL_REFUND_SECRET_777"
    key_id = "rzp_test_key_777"
    client = RazorpayClient(key_id=key_id, key_secret=secret_key)

    mock_instance = MagicMock()
    mock_instance.post.side_effect = httpx.RequestError(f"Refund connection error with ({key_id}:{secret_key})")
    mock_httpx_client.return_value.__enter__.return_value = mock_instance

    with pytest.raises(RazorpayClientException) as exc_info:
        client.refund_payment("pay_123", 1000, "idem_key_00001")

    error_msg = str(exc_info.value)
    assert secret_key not in error_msg
    assert key_id not in error_msg
    assert "[REDACTED_KEY_SECRET]" in error_msg
