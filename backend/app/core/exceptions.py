class FinGuardException(Exception):
    """Base exception for FinGuard domain errors."""
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class PolicyViolationException(FinGuardException):
    """Raised when a request violates security/spend policy."""
    def __init__(self, message: str):
        super().__init__(message=message, status_code=403)


class RiskThresholdExceededException(FinGuardException):
    """Raised when risk engine flags high risk score."""
    def __init__(self, message: str):
        super().__init__(message=message, status_code=422)


class TransactionStateInvalidException(FinGuardException):
    """Raised when operation is invalid for current transaction state."""
    def __init__(self, message: str):
        super().__init__(message=message, status_code=409)


class DuplicateOperationException(FinGuardException):
    """Raised when idempotency or duplicate webhook is detected."""
    def __init__(self, message: str):
        super().__init__(message=message, status_code=409)


class RazorpayClientException(FinGuardException):
    """Raised when downstream Razorpay API error occurs or credentials missing."""
    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message=message, status_code=status_code)
