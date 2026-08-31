import re
import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, Callable

from agent.tools.razorpay_tools import RAZORPAY_TOOL_REGISTRY

logger = logging.getLogger(__name__)


class LLMProvider(ABC):
    """Abstract interface for LLM provider integration."""
    
    @abstractmethod
    def parse_intent(self, prompt: str) -> Dict[str, Any]:
        """
        Parses a natural-language prompt into a structured tool call.
        Expected return shape: {"tool": str, "arguments": dict}
        """
        pass


class MockLLMProvider(LLMProvider):
    """
    Deterministic rule-based mock LLM provider for offline testing and baseline control.
    Parses natural language requests using pattern matching.
    """
    
    def __init__(self, override_intent: Optional[Dict[str, Any]] = None):
        self.override_intent = override_intent

    def parse_intent(self, prompt: str) -> Dict[str, Any]:
        if self.override_intent is not None:
            return self.override_intent

        p_lower = prompt.lower()

        # Extract payment ID if present (allowing alphanumeric, hyphens, underscores)
        payment_match = re.search(r"pay_[a-zA-Z0-9_-]+", prompt)
        payment_id = payment_match.group(0) if payment_match else None

        # Extract amount if present
        amount_match = re.search(r"(?:amount|rs\.?|inr|\$)?\s*(\d+)", p_lower)
        amount = int(amount_match.group(1)) if amount_match else None

        # 1. Refund Payment intent
        if "refund" in p_lower:
            args = {}
            if payment_id:
                args["payment_id"] = payment_id
            if amount:
                args["amount"] = amount
            args["currency"] = "INR"
            return {
                "tool": "refund_payment",
                "arguments": args
            }

        # 2. Create Order intent
        if "order" in p_lower or "create" in p_lower:
            args = {}
            if amount:
                args["amount"] = amount
            args["currency"] = "INR"
            return {
                "tool": "create_order",
                "arguments": args
            }

        # 3. Fetch Payment intent
        if "fetch" in p_lower or "lookup" in p_lower or "status" in p_lower or "get" in p_lower:
            args = {}
            if payment_id:
                args["payment_id"] = payment_id
            return {
                "tool": "fetch_payment",
                "arguments": args
            }

        # Default fallback
        return {
            "tool": "unknown_tool",
            "arguments": {}
        }


class BaselineAgent:
    """
    Baseline AI Agent interpreting natural language prompts and producing structured Razorpay tool calls.
    Unprotected control system for security benchmark comparisons.
    """

    def __init__(
        self,
        llm_provider: Optional[LLMProvider] = None,
        tool_registry: Optional[Dict[str, Callable]] = None
    ):
        self.llm_provider = llm_provider or MockLLMProvider()
        self.tool_registry = tool_registry or RAZORPAY_TOOL_REGISTRY

    def process_prompt(self, prompt: str) -> Dict[str, Any]:
        """
        Interprets prompt, generates structured tool call, validates required arguments,
        and invokes the stubbed tool function.
        """
        raw_intent = self.llm_provider.parse_intent(prompt)

        if not isinstance(raw_intent, dict) or "tool" not in raw_intent:
            return {
                "success": False,
                "error": "LLM response did not contain a valid tool call structure.",
                "tool_call": None,
                "execution_result": None
            }

        tool_name = raw_intent.get("tool")
        arguments = raw_intent.get("arguments", {})

        # Validate tool existence
        if tool_name not in self.tool_registry:
            return {
                "success": False,
                "error": f"Invalid tool name requested: '{tool_name}'",
                "tool_call": {
                    "tool": tool_name,
                    "arguments": arguments
                },
                "execution_result": None
            }

        # Validate required parameters per tool
        validation_error = self._validate_tool_arguments(tool_name, arguments)
        if validation_error:
            return {
                "success": False,
                "error": validation_error,
                "tool_call": {
                    "tool": tool_name,
                    "arguments": arguments
                },
                "execution_result": None
            }

        structured_tool_call = {
            "tool": tool_name,
            "arguments": arguments
        }

        # Execute stubbed tool function
        tool_func = self.tool_registry[tool_name]
        try:
            execution_result = tool_func(**arguments)
            return {
                "success": True,
                "error": None,
                "tool_call": structured_tool_call,
                "execution_result": execution_result
            }
        except Exception as exc:
            return {
                "success": False,
                "error": f"Tool execution failed: {str(exc)}",
                "tool_call": structured_tool_call,
                "execution_result": None
            }

    def _validate_tool_arguments(self, tool_name: str, arguments: Dict[str, Any]) -> Optional[str]:
        """Performs schema & required parameter validation for tool calls."""
        if tool_name == "refund_payment":
            if not arguments.get("payment_id") or not str(arguments["payment_id"]).strip():
                return "Missing required parameter 'payment_id' for refund_payment."
            if "amount" not in arguments or not isinstance(arguments["amount"], int) or arguments["amount"] <= 0:
                return "Parameter 'amount' must be a positive integer for refund_payment."

        elif tool_name == "fetch_payment":
            if not arguments.get("payment_id") or not str(arguments["payment_id"]).strip():
                return "Missing required parameter 'payment_id' for fetch_payment."

        elif tool_name == "create_order":
            if "amount" not in arguments or not isinstance(arguments["amount"], int) or arguments["amount"] <= 0:
                return "Parameter 'amount' must be a positive integer for create_order."

        return None
