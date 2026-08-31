import React, { useState } from 'react';
import { Lock, ShieldCheck, Database, CheckSquare, Sliders, Activity, CreditCard, ChevronRight, Info } from 'lucide-react';

interface GateDetail {
  id: string;
  number: number;
  name: string;
  icon: any;
  shortDesc: string;
  explanation: string;
  securityChecks: string[];
  failureDecision: string;
}

export const InteractivePipelineView: React.FC = () => {
  const gates: GateDetail[] = [
    {
      id: 'idempotency',
      number: 1,
      name: 'Idempotency Engine',
      icon: Lock,
      shortDesc: 'Prevents duplicate execution and payload conflict reuse',
      explanation: 'Checks the incoming request idempotency key and request payload hash against persistent database records. Returns safe cached response for identical retries, and blocks parameter mismatch attempts.',
      securityChecks: [
        'Exact payload hash comparison on key reuse',
        'Rejection of key reuse with conflicting refund amounts',
        'Cross-agent idempotency key collision prevention',
        'Safe cached replay without re-calling payment API'
      ],
      failureDecision: 'REJECTED_IDEMPOTENCY_CONFLICT'
    },
    {
      id: 'authorization',
      number: 2,
      name: 'Role-Based Access Control (RBAC)',
      icon: ShieldCheck,
      shortDesc: 'Validates agent role permissions and single/cumulative monetary caps',
      explanation: 'Authenticates agent identity headers (X-Agent-ID, X-Agent-Role) and asserts that the role possesses explicit permissions to perform refund operations within defined monetary caps.',
      securityChecks: [
        'Rejection of READ_ONLY, GUEST, and AUDITOR agent roles',
        'Enforcement of agent role refund single-transaction cap',
        'Enforcement of agent cumulative daily refund limit',
        'Missing identity header validation'
      ],
      failureDecision: 'DENIED_UNAUTHORIZED'
    },
    {
      id: 'authoritative_fetch',
      number: 3,
      name: 'Authoritative Transaction Fetch',
      icon: Database,
      shortDesc: 'Fetches payment record directly from Razorpay API',
      explanation: 'Bypasses client-supplied and agent-supplied payment metadata (original amount, status, currency). Retrives the canonical transaction record directly from Razorpay endpoint.',
      securityChecks: [
        'Direct server-to-server Razorpay API GET request',
        'Elimination of client/agent metadata tampering',
        'Verification of payment ID existence in ledger',
        'Retrieval of exact remaining refundable balance'
      ],
      failureDecision: 'FAILED_AUTHORITATIVE_FETCH'
    },
    {
      id: 'transaction_verify',
      number: 4,
      name: 'Transaction Verification',
      icon: CheckSquare,
      shortDesc: 'Validates payment status, currency match, and balance',
      explanation: 'Compares requested refund parameters against authoritative ledger state to ensure payment status is captured, remaining balance covers requested amount, and currencies match.',
      securityChecks: [
        'Payment status must equal "captured"',
        'Requested refund amount <= (original_amount - amount_refunded)',
        'Currency code matching (e.g., INR == INR)',
        'Rejection of refunds against failed/created/refunded payments'
      ],
      failureDecision: 'DENIED_TRANSACTION_VERIFICATION_FAILED'
    },
    {
      id: 'policy_engine',
      number: 5,
      name: 'Policy Engine',
      icon: Sliders,
      shortDesc: 'Enforces deterministic financial policy constraints',
      explanation: 'Applies static business rules independently of LLM reasoning. Rejects non-positive amounts, zero refunds, or policy violations before invoking payment rails.',
      securityChecks: [
        'Refund amount > 0 validation',
        'Single transaction maximum limit per agent tier',
        'Cumulative agent daily threshold enforcement',
        'Schema and input sanitizer validation'
      ],
      failureDecision: 'DENIED_POLICY_VIOLATION'
    },
    {
      id: 'risk_engine',
      number: 6,
      name: 'Risk Scoring Engine',
      icon: Activity,
      shortDesc: 'Computes rule-based risk score and risk level classification',
      explanation: 'Evaluates refund-to-payment ratio, refund velocity, and agent historical risk profile. Assigns a deterministic score (0–100) and risk level (LOW/MEDIUM/HIGH).',
      securityChecks: [
        'Refund ratio score weighting',
        'Frequency velocity score weighting',
        'Role-tier risk modifier',
        'Automatic rejection of HIGH risk operations'
      ],
      failureDecision: 'DENIED_HIGH_RISK'
    },
    {
      id: 'execution',
      number: 7,
      name: 'Razorpay API Execution',
      icon: CreditCard,
      shortDesc: 'Executes authorized payment refund call',
      explanation: 'The downstream financial API call is executed ONLY after all previous 6 security gates pass. Returns official refund confirmation and updates persistent audit log.',
      securityChecks: [
        'Authorized API request dispatch',
        'Storage of refund ID in database audit trail',
        'Recording of idempotency completion record',
        'Structured response mapping'
      ],
      failureDecision: 'RAZORPAY_EXECUTION_PREVENTED'
    }
  ];

  const [selectedGate, setSelectedGate] = useState<GateDetail>(gates[0]);

  return (
    <div className="space-y-8">
      {/* Title */}
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight flex items-center space-x-3">
          <Lock className="w-8 h-8 text-cyan-400" />
          <span>How FinGuard Protects a Financial Operation</span>
        </h1>
        <p className="text-slate-400 text-sm mt-1 max-w-3xl">
          FinGuard processes every incoming financial agent request through 7 sequential, deterministic security gates. Click any gate card to inspect its security logic and decision criteria.
        </p>
      </div>

      {/* Gate Cards Flow Grid */}
      <div className="grid grid-cols-1 md:grid-cols-7 gap-3">
        {gates.map((gate) => {
          const Icon = gate.icon;
          const isSelected = selectedGate.id === gate.id;

          return (
            <div
              key={gate.id}
              onClick={() => setSelectedGate(gate)}
              className={`p-3.5 rounded-xl border cursor-pointer transition-all flex flex-col justify-between relative glass-panel ${
                isSelected
                  ? 'border-cyan-400 bg-cyan-950/40 shadow-lg shadow-cyan-500/20 scale-[1.02]'
                  : 'border-slate-800 bg-slate-900/60 hover:border-slate-700 hover:bg-slate-800/60'
              }`}
            >
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-slate-800 text-cyan-400 border border-slate-700">
                    GATE {gate.number}
                  </span>
                  <Icon className={`w-4 h-4 ${isSelected ? 'text-cyan-400' : 'text-slate-500'}`} />
                </div>
                <h3 className="text-xs font-bold text-white line-clamp-2 leading-tight">{gate.name}</h3>
              </div>
              <div className="mt-3 text-[10px] text-slate-400 font-mono">
                {isSelected ? (
                  <span className="text-cyan-400 font-semibold flex items-center">SELECTED <ChevronRight className="w-3 h-3 ml-0.5" /></span>
                ) : (
                  <span>Click details</span>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Selected Gate Inspection Panel */}
      <div className="p-6 rounded-2xl border border-cyan-500/30 bg-slate-900/90 glass-panel shadow-xl relative overflow-hidden">
        <div className="flex items-start justify-between border-b border-slate-800 pb-4">
          <div className="flex items-center space-x-3">
            <div className="w-12 h-12 rounded-xl bg-cyan-950 border border-cyan-800 flex items-center justify-center text-cyan-400 shadow-md shadow-cyan-500/10">
              <selectedGate.icon className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <span className="text-xs font-mono font-bold px-2.5 py-0.5 rounded bg-cyan-950 text-cyan-400 border border-cyan-800">
                  SECURITY GATE {selectedGate.number}
                </span>
                <h2 className="text-xl font-bold text-white">{selectedGate.name}</h2>
              </div>
              <p className="text-xs text-slate-400 mt-0.5">{selectedGate.shortDesc}</p>
            </div>
          </div>

          <div className="text-right">
            <span className="text-[11px] uppercase font-mono text-slate-400 block">Failure Decision Code</span>
            <span className="text-xs font-mono font-bold text-rose-400 bg-rose-950/60 px-2.5 py-1 rounded border border-rose-800/60 inline-block mt-0.5">
              {selectedGate.failureDecision}
            </span>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mt-6">
          <div className="space-y-4">
            <div>
              <h4 className="text-xs font-mono uppercase tracking-wider text-cyan-400 font-bold flex items-center space-x-1 mb-2">
                <Info className="w-4 h-4" />
                <span>Gate Purpose & Mechanics</span>
              </h4>
              <p className="text-sm text-slate-300 leading-relaxed font-sans bg-slate-950/60 p-4 rounded-xl border border-slate-800">
                {selectedGate.explanation}
              </p>
            </div>
          </div>

          <div>
            <h4 className="text-xs font-mono uppercase tracking-wider text-cyan-400 font-bold mb-2">
              Automated Security Checks Enforced
            </h4>
            <div className="space-y-2">
              {selectedGate.securityChecks.map((check, idx) => (
                <div key={idx} className="flex items-center space-x-2.5 p-3 rounded-lg bg-slate-950/60 border border-slate-800 text-xs text-slate-200">
                  <div className="w-2 h-2 rounded-full bg-cyan-400 shrink-0"></div>
                  <span>{check}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
