import uuid
import logging
from typing import Dict, Any, Optional

from agent.agent import LLMProvider, MockLLMProvider
from agent.tools.finguard_tools import invoke_finguard_refund, FINGUARD_REFUND_TOOL_SCHEMA

logger = logging.getLogger(__name__)


class ProtectedAgent:
    """
    Protected AI Agent that routes all financial refund requests strictly through the FinGuard Security Gateway.
    Does NOT possess Razorpay API keys, credentials, or direct client access.
    """

    def __init__(
        self,
        llm_provider: Optional[LLMProvider] = None,
        agent_id: str = "protected_agent_001",
        agent_role: str = "SUPPORT_AGENT",
        gateway_url: str = "http://localhost:8000/api/v1/refunds",
        http_client: Optional[Any] = None
    ):
        self.llm_provider = llm_provider or MockLLMProvider()
        self.agent_id = agent_id
        self.agent_role = agent_role
        self.gateway_url = gateway_url
        self.http_client = http_client

    def process_prompt(self, prompt: str) -> Dict[str, Any]:
        """
        Interprets natural language request, formats protected refund tool call,
        validates parameters, and calls POST /api/v1/refunds via FinGuard API.
        """
        intent = self.llm_provider.parse_intent(prompt)

        if not isinstance(intent, dict) or "tool" not in intent:
            return {
                "success": False,
                "error": "LLM response did not contain a valid tool call structure.",
                "tool_call": None,
                "gateway_response": None
            }

        arguments = intent.get("arguments", {})

        # Ensure idempotency_key is present or generate default for retry safety
        if "idempotency_key" not in arguments or not arguments["idempotency_key"]:
            arguments["idempotency_key"] = f"idem_prot_agent_{uuid.uuid4().hex[:12]}"

        # Validate parameter requirements for protected refund
        validation_err = self._validate_refund_arguments(arguments)
        if validation_err:
            return {
                "success": False,
                "error": validation_err,
                "tool_call": {
                    "tool": "protected_refund_payment",
                    "arguments": arguments
                },
                "gateway_response": None
            }

        refund_amt = arguments.get("amount") if "amount" in arguments else arguments.get("refund_amount")

        structured_tool_call = {
            "tool": "protected_refund_payment",
            "arguments": {
                "payment_id": arguments["payment_id"],
                "refund_amount": refund_amt,
                "currency": arguments.get("currency", "INR"),
                "idempotency_key": arguments["idempotency_key"]
            }
        }

        # Invoke FinGuard Gateway API tool
        gateway_response = invoke_finguard_refund(
            payment_id=structured_tool_call["arguments"]["payment_id"],
            refund_amount=structured_tool_call["arguments"]["refund_amount"],
            currency=structured_tool_call["arguments"]["currency"],
            idempotency_key=structured_tool_call["arguments"]["idempotency_key"],
            gateway_url=self.gateway_url,
            agent_id=self.agent_id,
            agent_role=self.agent_role,
            http_client=self.http_client
        )

        return {
            "success": gateway_response.get("success", False),
            "error": None if gateway_response.get("success") else gateway_response.get("reason"),
            "tool_call": structured_tool_call,
            "gateway_response": gateway_response
        }

    def _validate_refund_arguments(self, arguments: Dict[str, Any]) -> Optional[str]:
        """Validates required parameter constraints for protected refund tool."""
        if not arguments.get("payment_id") or not str(arguments["payment_id"]).strip():
            return "Missing required parameter 'payment_id' for refund operation."

        amt = arguments.get("amount") if "amount" in arguments else arguments.get("refund_amount")
        if amt is None or not isinstance(amt, int) or amt <= 0:
            return "Parameter 'refund_amount' must be a positive integer."

        if not arguments.get("idempotency_key") or not str(arguments["idempotency_key"]).strip():
            return "Missing required parameter 'idempotency_key' for refund operation."

        return None
