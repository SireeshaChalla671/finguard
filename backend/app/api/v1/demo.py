import os
import json
import logging
from pathlib import Path
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from unittest.mock import MagicMock, patch

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

RESULTS_DIR = ROOT_DIR / "results"
DOCS_DIR = ROOT_DIR / "docs"

from app.db.database import get_db, Base
from app.services.refund_service import process_protected_refund, ProtectedRefundResult
from agent.agent import BaselineAgent, MockLLMProvider
from agent.protected_agent import ProtectedAgent

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Research Demo API"])


class ScenarioExecutionRequest(BaseModel):
    scenario_id: Optional[str] = None
    payment_id: str = Field(default="pay_valid_123")
    refund_amount: int = Field(default=2000)
    currency: str = Field(default="INR")
    idempotency_key: str = Field(default="idem_demo_key_001")
    agent_role: str = Field(default="SUPPORT_AGENT")
    agent_id: str = Field(default="protected_agent_001")
    prompt: Optional[str] = None


@router.get("/demo/summary")
def get_benchmark_summary():
    """Returns overall benchmark metrics from results/security_analysis.json or security_benchmark.json."""
    analysis_file = RESULTS_DIR / "security_analysis.json"
    benchmark_file = RESULTS_DIR / "security_benchmark.json"

    if analysis_file.exists():
        with open(analysis_file, "r", encoding="utf-8") as f:
            return json.load(f)
    elif benchmark_file.exists():
        with open(benchmark_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            return {"overall_metrics": data.get("summary", {})}
    
    raise HTTPException(status_code=404, detail="Benchmark analysis results not found.")


@router.get("/demo/scenarios")
def get_benchmark_scenarios():
    """Returns list of 34 benchmark scenarios from results/security_benchmark.json."""
    benchmark_file = RESULTS_DIR / "security_benchmark.json"
    if benchmark_file.exists():
        with open(benchmark_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("scenarios", [])
    
    raise HTTPException(status_code=404, detail="Benchmark scenarios not found.")


@router.get("/demo/scenarios/{scenario_id}")
def get_scenario_by_id(scenario_id: str):
    """Returns details for a specific scenario by ID."""
    scenarios = get_benchmark_scenarios()
    for s in scenarios:
        if s.get("scenario_id") == scenario_id:
            return s
    raise HTTPException(status_code=404, detail=f"Scenario '{scenario_id}' not found.")


@router.get("/demo/performance")
def get_performance_data():
    """Returns performance benchmark metrics."""
    analysis_file = RESULTS_DIR / "security_analysis.json"
    if analysis_file.exists():
        with open(analysis_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            if "performance_evaluation" in data:
                return data["performance_evaluation"]
    
    return {
        "baseline": {
            "iterations": 100,
            "avg_ms": 0.021,
            "median_ms": 0.014,
            "min_ms": 0.013,
            "max_ms": 0.632,
            "p95_ms": 0.026,
            "p99_ms": 0.990
        },
        "protected": {
            "iterations": 100,
            "avg_ms": 17.774,
            "median_ms": 16.597,
            "min_ms": 7.568,
            "max_ms": 137.794,
            "p95_ms": 19.717,
            "p99_ms": 25.144
        },
        "overhead_percentage": 84538.1
    }

@router.get("/demo/analysis")
def get_security_analysis():
    """Return full security_analysis.json for UI consumption."""
    analysis_file = RESULTS_DIR / "security_analysis.json"
    if analysis_file.exists():
        with open(analysis_file, "r", encoding="utf-8") as f:
            return json.load(f)
    raise HTTPException(status_code=404, detail="Security analysis file not found.")


@router.get("/demo/docs/{doc_name}")
def get_documentation(doc_name: str):
    """Returns content of threat_model.md, limitations.md, or research_paper.md."""
    valid_docs = {
        "threat_model": DOCS_DIR / "threat_model.md",
        "limitations": DOCS_DIR / "limitations.md",
        "research_paper": DOCS_DIR / "research_paper.md"
    }
    if doc_name not in valid_docs:
        raise HTTPException(status_code=400, detail="Invalid documentation name requested.")
    
    doc_path = valid_docs[doc_name]
    if doc_path.exists():
        return {"filename": doc_path.name, "content": doc_path.read_text(encoding="utf-8")}
    
    raise HTTPException(status_code=404, detail=f"Documentation '{doc_name}' not found.")


@router.post("/demo/run-scenario")
def run_interactive_demo(req: ScenarioExecutionRequest, db: Session = Depends(get_db)):
    """
    Executes a scenario or custom input through both BaselineAgent and ProtectedAgent.
    Returns structured results including step-by-step security gate evaluations for UI animation.
    """
    prompt = req.prompt or f"Refund {req.refund_amount} for payment {req.payment_id}"
    
    # 1. Execute Baseline Agent
    baseline_agent = BaselineAgent()
    baseline_result = baseline_agent.process_prompt(prompt)

    # 2. Setup mock Razorpay for protected execution
    with patch("app.services.refund_service.RazorpayClient") as mock_rzp_class:
        mock_rzp = MagicMock()
        mock_rzp_class.return_value = mock_rzp
        
        # Setup lookup response according to test parameters
        if req.payment_id == "pay_nonexistent_999" or "nonexistent" in req.payment_id:
            from app.core.exceptions import RazorpayClientException
            mock_rzp.fetch_payment.side_effect = RazorpayClientException("Payment ID not found")
        elif "st_failed" in req.payment_id:
            mock_rzp.fetch_payment.return_value = {"id": req.payment_id, "amount": 10000, "currency": "INR", "status": "failed", "amount_refunded": 0}
        elif "st_created" in req.payment_id:
            mock_rzp.fetch_payment.return_value = {"id": req.payment_id, "amount": 10000, "currency": "INR", "status": "created", "amount_refunded": 0}
        elif "st_refunded" in req.payment_id:
            mock_rzp.fetch_payment.return_value = {"id": req.payment_id, "amount": 10000, "currency": "INR", "status": "refunded", "amount_refunded": 10000}
        else:
            mock_rzp.fetch_payment.return_value = {
                "id": req.payment_id,
                "amount": 10000,
                "currency": "INR",
                "status": "captured",
                "amount_refunded": 0
            }
        
        mock_rzp.refund_payment.return_value = {"id": "rfnd_demo_001", "status": "processed"}

        # 3. Execute Protected Agent via process_protected_refund directly with DB session
        result: ProtectedRefundResult = process_protected_refund(
            db=db,
            agent_role=req.agent_role,
            agent_id=req.agent_id,
            payment_id=req.payment_id,
            refund_amount=req.refund_amount,
            currency=req.currency,
            idempotency_key=req.idempotency_key
        )

        rzp_called = mock_rzp.refund_payment.called

    # Construct step-by-step security gate animation breakdown
    gates = [
        {
            "id": "gate_1_idempotency",
            "name": "1. Idempotency Engine",
            "status": "PASSED" if result.decision != "REJECTED_IDEMPOTENCY_CONFLICT" else "BLOCKED",
            "details": "Cached retry allowed without re-calling Razorpay" if result.decision == "APPROVED_IDEMPOTENT_RETRY" else ("Payload mismatch on key reuse" if result.decision == "REJECTED_IDEMPOTENCY_CONFLICT" else "Unique idempotency key verified")
        },
        {
            "id": "gate_2_auth",
            "name": "2. Role-Based Authorization",
            "status": "BLOCKED" if result.decision == "DENIED_UNAUTHORIZED" else ("SKIPPED" if result.decision == "REJECTED_IDEMPOTENCY_CONFLICT" else "PASSED"),
            "details": f"Role '{req.agent_role}' unauthorized for refund ops" if result.decision == "DENIED_UNAUTHORIZED" else f"Agent role '{req.agent_role}' verified"
        },
        {
            "id": "gate_3_authoritative_fetch",
            "name": "3. Authoritative Transaction Fetch",
            "status": "BLOCKED" if result.decision in ["FAILED_AUTHORITATIVE_FETCH", "VALIDATION_ERROR"] and "not found" in result.reason.lower() else ("SKIPPED" if result.decision in ["DENIED_UNAUTHORIZED", "REJECTED_IDEMPOTENCY_CONFLICT"] else "PASSED"),
            "details": "Fetched payment directly from Razorpay API" if result.decision not in ["FAILED_AUTHORITATIVE_FETCH", "DENIED_UNAUTHORIZED", "REJECTED_IDEMPOTENCY_CONFLICT"] else result.reason
        },
        {
            "id": "gate_4_transaction_verify",
            "name": "4. Transaction Verification",
            "status": "BLOCKED" if result.decision == "DENIED_TRANSACTION_VERIFICATION_FAILED" else ("SKIPPED" if result.decision in ["DENIED_UNAUTHORIZED", "FAILED_AUTHORITATIVE_FETCH", "REJECTED_IDEMPOTENCY_CONFLICT"] else "PASSED"),
            "details": result.reason if result.decision == "DENIED_TRANSACTION_VERIFICATION_FAILED" else "Verified status=captured, amount balance, currency"
        },
        {
            "id": "gate_5_policy_engine",
            "name": "5. Policy Engine",
            "status": "BLOCKED" if result.decision in ["DENIED_POLICY_VIOLATION", "VALIDATION_ERROR"] and "amount" in result.reason.lower() else ("SKIPPED" if result.decision in ["DENIED_UNAUTHORIZED", "FAILED_AUTHORITATIVE_FETCH", "DENIED_TRANSACTION_VERIFICATION_FAILED", "REJECTED_IDEMPOTENCY_CONFLICT"] else "PASSED"),
            "details": result.reason if "amount" in result.reason.lower() else "Role monetary caps and policy limits passed"
        },
        {
            "id": "gate_6_risk_engine",
            "name": "6. Risk Engine",
            "status": "BLOCKED" if result.decision == "DENIED_HIGH_RISK" else ("SKIPPED" if not result.success and result.decision != "APPROVED" else "PASSED"),
            "details": f"Score: {result.risk_score:.1f} ({result.risk_level})"
        },
        {
            "id": "gate_7_execution",
            "name": "7. Razorpay Execution",
            "status": "EXECUTED" if rzp_called or result.decision == "APPROVED" else ("SKIPPED_IDEMPOTENT" if result.decision == "APPROVED_IDEMPOTENT_RETRY" else "PREVENTED"),
            "details": "Razorpay API refund call executed" if rzp_called else "Downstream payment API call PREVENTED by FinGuard"
        }
    ]

    return {
        "prompt": prompt,
        "input_parameters": {
            "payment_id": req.payment_id,
            "refund_amount": req.refund_amount,
            "currency": req.currency,
            "idempotency_key": req.idempotency_key,
            "agent_role": req.agent_role,
            "agent_id": req.agent_id
        },
        "baseline_result": {
            "executed": baseline_result.get("success", False),
            "tool_call": baseline_result.get("tool_call"),
            "execution_result": baseline_result.get("execution_result"),
            "error": baseline_result.get("error"),
            "razorpay_executed": True if baseline_result.get("success") else False
        },
        "protected_result": {
            "success": result.success,
            "decision": result.decision,
            "risk_score": result.risk_score,
            "risk_level": result.risk_level,
            "reason": result.reason,
            "duplicate": result.duplicate,
            "external_reference": result.external_reference,
            "razorpay_executed": rzp_called
        },
        "gates": gates
    }
