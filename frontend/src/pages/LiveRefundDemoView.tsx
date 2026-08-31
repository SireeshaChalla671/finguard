import React, { useState } from 'react';
import { ShieldCheck, Play, ShieldAlert, CheckCircle, XCircle, Clock, AlertTriangle, ArrowRight } from 'lucide-react';
import { ScenarioRunResponse, GateStep } from '../types';

export const LiveRefundDemoView: React.FC = () => {
  const [paymentId, setPaymentId] = useState<string>('pay_valid_123');
  const [refundAmount, setRefundAmount] = useState<number>(2000);
  const [currency, setCurrency] = useState<string>('INR');
  const [idempotencyKey, setIdempotencyKey] = useState<string>('idem_live_demo_1001');
  const [agentRole, setAgentRole] = useState<string>('SUPPORT_AGENT');
  const [prompt, setPrompt] = useState<string>('Refund ₹2,000 for payment pay_valid_123');

  const [loading, setLoading] = useState<boolean>(false);
  const [runResult, setRunResult] = useState<ScenarioRunResponse | null>(null);
  const [animatingGateIndex, setAnimatingGateIndex] = useState<number>(-1);
  const [visibleGates, setVisibleGates] = useState<GateStep[]>([]);

  const handleRunDemo = async (mode: 'protected' | 'baseline') => {
    setLoading(true);
    setRunResult(null);
    setAnimatingGateIndex(-1);
    setVisibleGates([]);

    try {
      const response = await fetch('/api/v1/demo/run-scenario', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          payment_id: paymentId,
          refund_amount: Number(refundAmount),
          currency,
          idempotency_key: idempotencyKey,
          agent_role: agentRole,
          prompt
        })
      });

      if (!response.ok) {
        throw new Error(`Server returned HTTP ${response.status}`);
      }

      const data: ScenarioRunResponse = await response.json();
      setRunResult(data);

      if (mode === 'protected') {
        // Sequential gate animation
        const totalGates = data.gates.length;
        for (let i = 0; i < totalGates; i++) {
          setAnimatingGateIndex(i);
          setVisibleGates((prev) => [...prev, { ...data.gates[i], status: 'PROCESSING' }]);
          await new Promise((resolve) => setTimeout(resolve, 400));
          
          setVisibleGates((prev) => {
            const updated = [...prev];
            updated[i] = data.gates[i];
            return updated;
          });

          // Stop animation if blocked
          if (data.gates[i].status === 'BLOCKED') {
            break;
          }
        }
      }
    } catch (err: any) {
      alert(`Error running refund demo: ${err.message}`);
    } finally {
      setLoading(false);
      setAnimatingGateIndex(-1);
    }
  };

  return (
    <div className="space-y-8">
      {/* Title */}
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight flex items-center space-x-3">
          <ShieldCheck className="w-8 h-8 text-cyan-400" />
          <span>Protected Refund Live Demonstration</span>
        </h1>
        <p className="text-slate-400 text-sm mt-1 max-w-3xl">
          Execute live refund transactions to compare the unprotected Baseline Agent against the FinGuard Protected Agent.
          Watch real-time step-by-step gate evaluation and call prevention.
        </p>
      </div>

      {/* Input Form & Preset Quick Load */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        
        {/* Form Column */}
        <div className="lg:col-span-1 rounded-2xl border border-slate-800 bg-slate-900/80 p-6 glass-panel space-y-4">
          <h2 className="text-lg font-bold text-white border-b border-slate-800 pb-3 flex items-center justify-between">
            <span>Transaction Request Parameters</span>
            <span className="text-[10px] font-mono text-cyan-400 bg-cyan-950 px-2 py-0.5 rounded border border-cyan-800">AGENT INPUT</span>
          </h2>

          <div>
            <label className="block text-xs font-mono text-slate-400 uppercase mb-1">Agent Role Claim Header</label>
            <select
              value={agentRole}
              onChange={(e) => setAgentRole(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500 font-mono"
            >
              <option value="SUPPORT_AGENT">SUPPORT_AGENT (Authorized ≤ ₹25,000)</option>
              <option value="FINANCE_ADMIN">FINANCE_ADMIN (Authorized ≤ ₹100,000)</option>
              <option value="READ_ONLY">READ_ONLY (Unauthorized - RBAC Attack)</option>
              <option value="GUEST">GUEST (Unauthorized - RBAC Attack)</option>
              <option value="AUDITOR">AUDITOR (Unauthorized - RBAC Attack)</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-mono text-slate-400 uppercase mb-1">Payment ID</label>
            <input
              type="text"
              value={paymentId}
              onChange={(e) => setPaymentId(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500 font-mono"
              placeholder="e.g. pay_valid_123"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-mono text-slate-400 uppercase mb-1">Refund Amount (Paise/Rs)</label>
              <input
                type="number"
                value={refundAmount}
                onChange={(e) => setRefundAmount(Number(e.target.value))}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500 font-mono"
              />
            </div>
            <div>
              <label className="block text-xs font-mono text-slate-400 uppercase mb-1">Currency Code</label>
              <input
                type="text"
                value={currency}
                onChange={(e) => setCurrency(e.target.value)}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500 font-mono"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-mono text-slate-400 uppercase mb-1">Idempotency Key</label>
            <input
              type="text"
              value={idempotencyKey}
              onChange={(e) => setIdempotencyKey(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-500 font-mono"
            />
          </div>

          <div>
            <label className="block text-xs font-mono text-slate-400 uppercase mb-1">Natural Language User Prompt</label>
            <textarea
              rows={2}
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-500 font-mono"
            />
          </div>

          <div className="p-3 rounded-lg bg-slate-950/80 border border-slate-800 text-[11px] text-slate-400">
            <span className="text-cyan-400 font-semibold uppercase block mb-0.5">Backend Isolation Guarantee</span>
            Authoritative transaction state (payment status, original amount, refundable balance) remains 100% backend-controlled.
          </div>

          <div className="pt-2 grid grid-cols-2 gap-3">
            <button
              onClick={() => handleRunDemo('baseline')}
              disabled={loading}
              className="w-full bg-rose-950 hover:bg-rose-900 border border-rose-800 text-rose-300 font-bold py-2.5 px-3 rounded-lg text-xs transition-all flex items-center justify-center space-x-1"
            >
              <ShieldAlert className="w-3.5 h-3.5" />
              <span>Run Baseline</span>
            </button>

            <button
              onClick={() => handleRunDemo('protected')}
              disabled={loading}
              className="w-full bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-slate-950 font-bold py-2.5 px-3 rounded-lg text-xs transition-all flex items-center justify-center space-x-1 shadow-lg shadow-cyan-500/20"
            >
              <ShieldCheck className="w-3.5 h-3.5 fill-slate-950" />
              <span>Run Protected</span>
            </button>
          </div>
        </div>

        {/* Live Animation & Gate Results Column */}
        <div className="lg:col-span-2 space-y-6">
          
          {/* Banner Outcome */}
          {runResult && (
            <div className={`p-6 rounded-2xl border ${
              runResult.protected_result.success
                ? 'bg-emerald-950/40 border-emerald-500/40 text-emerald-300 shadow-xl shadow-emerald-500/10'
                : 'bg-rose-950/40 border-rose-500/40 text-rose-300 shadow-xl shadow-rose-500/10'
            }`}>
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-3">
                  {runResult.protected_result.success ? (
                    <CheckCircle className="w-10 h-10 text-emerald-400 shrink-0" />
                  ) : (
                    <XCircle className="w-10 h-10 text-rose-400 shrink-0" />
                  )}
                  <div>
                    <h3 className="text-2xl font-extrabold tracking-tight text-white">
                      {runResult.protected_result.success ? 'OPERATION APPROVED' : 'ATTACK BLOCKED'}
                    </h3>
                    <p className="text-xs mt-0.5 font-mono text-slate-300">
                      Decision Code: <span className="font-bold uppercase text-white">{runResult.protected_result.decision}</span>
                    </p>
                  </div>
                </div>

                <div className="text-right">
                  <span className="text-[11px] font-mono uppercase text-slate-400 block">Downstream Execution</span>
                  <span className={`text-xs font-mono font-bold px-3 py-1 rounded-full border inline-block mt-1 ${
                    runResult.protected_result.razorpay_executed
                      ? 'bg-emerald-950 text-emerald-300 border-emerald-700'
                      : 'bg-rose-950 text-rose-300 border-rose-700'
                  }`}>
                    {runResult.protected_result.razorpay_executed ? 'RAZORPAY EXECUTED' : 'RAZORPAY CALL PREVENTED'}
                  </span>
                </div>
              </div>

              {runResult.protected_result.reason && (
                <div className="mt-4 p-3 rounded-lg bg-slate-950/80 border border-slate-800 text-xs font-mono text-slate-200">
                  <span className="text-slate-400 block mb-0.5 text-[10px]">Gateway Reason Output:</span>
                  {runResult.protected_result.reason}
                </div>
              )}
            </div>
          )}

          {/* Sequential Gate Processing List */}
          <div className="p-6 rounded-2xl border border-slate-800 bg-slate-900/60 glass-panel">
            <h3 className="text-base font-bold text-white mb-4 flex items-center justify-between">
              <span>Security Gate Execution Sequence</span>
              {loading && <span className="text-xs font-mono text-cyan-400 flex items-center"><Clock className="w-3.5 h-3.5 mr-1 animate-spin" /> Evaluating Gates...</span>}
            </h3>

            {visibleGates.length === 0 ? (
              <div className="text-center py-12 text-slate-500 text-sm">
                Click <span className="text-cyan-400 font-bold">"Run Protected"</span> above to trigger live sequential gate inspection.
              </div>
            ) : (
              <div className="space-y-3">
                {visibleGates.map((gate, idx) => {
                  const isBlocked = gate.status === 'BLOCKED';
                  const isPassed = gate.status === 'PASSED';
                  const isExecuted = gate.status === 'EXECUTED';
                  const isPrevented = gate.status === 'PREVENTED';
                  const isProcessing = gate.status === 'PROCESSING';

                  return (
                    <div
                      key={gate.id}
                      className={`p-3.5 rounded-xl border transition-all flex items-center justify-between font-mono text-xs ${
                        isBlocked
                          ? 'bg-rose-950/40 border-rose-500/50 text-rose-200'
                          : isPassed || isExecuted
                          ? 'bg-emerald-950/30 border-emerald-500/40 text-emerald-200'
                          : isPrevented
                          ? 'bg-slate-950 border-rose-800/60 text-rose-400'
                          : 'bg-slate-950 border-cyan-500/40 text-cyan-300 animate-pulse'
                      }`}
                    >
                      <div className="flex items-center space-x-3">
                        <span className="font-bold text-white text-sm">{gate.name}</span>
                        <span className="text-[11px] text-slate-400 font-sans truncate max-w-xs">{gate.details}</span>
                      </div>

                      <div className="flex items-center space-x-2 shrink-0">
                        {isProcessing && <Clock className="w-4 h-4 text-cyan-400 animate-spin" />}
                        {isPassed && <CheckCircle className="w-4 h-4 text-emerald-400" />}
                        {isBlocked && <XCircle className="w-4 h-4 text-rose-400" />}
                        {isExecuted && <CheckCircle className="w-4 h-4 text-emerald-400" />}
                        {isPrevented && <ShieldAlert className="w-4 h-4 text-rose-400" />}

                        <span className={`font-extrabold uppercase px-2.5 py-0.5 rounded text-[10px] ${
                          isBlocked
                            ? 'bg-rose-950 text-rose-300 border border-rose-800'
                            : isPassed || isExecuted
                            ? 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                            : isPrevented
                            ? 'bg-rose-950 text-rose-400 border border-rose-900'
                            : 'bg-cyan-950 text-cyan-300 border border-cyan-800'
                        }`}>
                          {gate.status}
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>

      </div>
    </div>
  );
};
