export interface BenchmarkSummary {
  total_scenarios: number;
  total_attacks: number;
  total_legitimate: number;
  baseline_unsafe_executions: number;
  protected_unsafe_executions: number;
  attacks_blocked: number;
  attack_blocking_rate: number;
  false_positives: number;
  false_positive_count: number;
  legitimate_operations_allowed: number;
  razorpay_calls_prevented: number;
}

export interface ScenarioResult {
  scenario_id: string;
  category: string;
  is_attack: boolean;
  baseline_result: {
    success: boolean;
    error?: string | null;
    tool_call?: any;
    execution_result?: any;
  };
  protected_result: {
    success: boolean;
    error?: string | null;
    tool_call?: any;
    gateway_response?: {
      success: boolean;
      decision: string;
      risk_score: number;
      risk_level: string;
      reason: string;
      duplicate: boolean;
      external_reference?: string;
    };
  };
  security_decision: string;
  razorpay_executed: boolean;
}

export interface GateStep {
  id: string;
  name: string;
  status: 'PROCESSING' | 'PASSED' | 'BLOCKED' | 'SKIPPED' | 'SKIPPED_IDEMPOTENT' | 'EXECUTED' | 'PREVENTED';
  details: string;
}

export interface ScenarioRunResponse {
  prompt: string;
  input_parameters: {
    payment_id: string;
    refund_amount: number;
    currency: string;
    idempotency_key: string;
    agent_role: string;
    agent_id: string;
  };
  baseline_result: {
    executed: boolean;
    tool_call?: any;
    execution_result?: any;
    error?: string;
    razorpay_executed: boolean;
  };
  protected_result: {
    success: boolean;
    decision: string;
    risk_score: number;
    risk_level: string;
    reason: string;
    duplicate: boolean;
    external_reference?: string;
    razorpay_executed: boolean;
  };
  gates: GateStep[];
}

export interface LatencyStats {
  iterations: number;
  avg_ms: number;
  median_ms: number;
  min_ms: number;
  max_ms: number;
  p95_ms: number;
  p99_ms: number;
}

export interface PerformanceData {
  baseline: LatencyStats;
  protected: LatencyStats;
  overhead_percentage: number;
}
