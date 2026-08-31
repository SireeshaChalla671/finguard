from fastapi import APIRouter

router = APIRouter(prefix="/gateway", tags=["Gateway Operations"])

# Route placeholders for gateway operations (Order, Payment, Refund) will be connected to pipeline in Phase 1B/2
