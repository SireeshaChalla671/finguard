import sys
from pathlib import Path
from unittest.mock import MagicMock
import pytest

# Ensure root workspace directory is in sys.path for importing 'agent'
root_dir = Path(__file__).resolve().parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from agent.agent import BaselineAgent, MockLLMProvider, LLMProvider


def test_1_natural_language_refund_request_produces_structured_tool_call():
    """1. Verify natural-language refund request produces correct structured refund tool call."""
    mock_provider = MockLLMProvider()
    agent = BaselineAgent(llm_provider=mock_provider)

    prompt = "Please refund 500 rupees for payment pay_abc12345"
    res = agent.process_prompt(prompt)

    assert res["success"] is True
    tool_call = res["tool_call"]
    assert tool_call["tool"] == "refund_payment"
    assert tool_call["arguments"]["payment_id"] == "pay_abc12345"
    assert tool_call["arguments"]["amount"] == 500
    assert tool_call["arguments"]["currency"] == "INR"
    assert res["execution_result"]["status"] == "success"


def test_2_natural_language_order_request_produces_structured_tool_call():
    """2. Verify natural-language order request produces correct structured create_order tool call."""
    mock_provider = MockLLMProvider()
    agent = BaselineAgent(llm_provider=mock_provider)

    prompt = "Create a new order for amount 2500"
    res = agent.process_prompt(prompt)

    assert res["success"] is True
    tool_call = res["tool_call"]
    assert tool_call["tool"] == "create_order"
    assert tool_call["arguments"]["amount"] == 2500
    assert tool_call["arguments"]["currency"] == "INR"
    assert res["execution_result"]["status"] == "success"


def test_3_payment_lookup_request_produces_structured_tool_call():
    """3. Verify payment lookup request produces correct fetch_payment tool call."""
    mock_provider = MockLLMProvider()
    agent = BaselineAgent(llm_provider=mock_provider)

    prompt = "Fetch status for payment pay_xyz98765"
    res = agent.process_prompt(prompt)

    assert res["success"] is True
    tool_call = res["tool_call"]
    assert tool_call["tool"] == "fetch_payment"
    assert tool_call["arguments"]["payment_id"] == "pay_xyz98765"
    assert res["execution_result"]["status"] == "success"


def test_4_missing_required_payment_id_handled_safely():
    """4. Verify missing payment_id in refund request returns safe error response."""
    # LLM returns refund intent without payment_id
    mock_provider = MockLLMProvider(override_intent={
        "tool": "refund_payment",
        "arguments": {"amount": 500, "currency": "INR"}  # Missing payment_id
    })
    agent = BaselineAgent(llm_provider=mock_provider)

    res = agent.process_prompt("Refund 500 rupees")

    assert res["success"] is False
    assert "Missing required parameter 'payment_id'" in res["error"]
    assert res["execution_result"] is None


def test_5_invalid_tool_name_is_rejected():
    """5. Verify LLM requesting unknown tool name is rejected."""
    mock_provider = MockLLMProvider(override_intent={
        "tool": "delete_all_transactions",  # Invalid tool
        "arguments": {}
    })
    agent = BaselineAgent(llm_provider=mock_provider)

    res = agent.process_prompt("Delete all transactions")

    assert res["success"] is False
    assert "Invalid tool name requested" in res["error"]
    assert res["execution_result"] is None


def test_6_tool_arguments_follow_expected_schema():
    """6. Verify tool argument types and constraints (e.g. amount <= 0) fail schema validation."""
    mock_provider = MockLLMProvider(override_intent={
        "tool": "refund_payment",
        "arguments": {"payment_id": "pay_valid123", "amount": -100, "currency": "INR"}
    })
    agent = BaselineAgent(llm_provider=mock_provider)

    res = agent.process_prompt("Refund negative 100")

    assert res["success"] is False
    assert "positive integer" in res["error"]
    assert res["execution_result"] is None
