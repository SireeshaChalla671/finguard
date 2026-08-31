import React from 'react';
import { ShieldAlert, ShieldCheck, ArrowRight, XCircle, CheckCircle, AlertTriangle, Cpu } from 'lucide-react';

export const BaselineVsProtectedView: React.FC = () => {
  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight flex items-center space-x-3">
          <Cpu className="w-8 h-8 text-cyan-400" />
          <span>Baseline Agent vs. Protected Agent Comparison</span>
        </h1>
        <p className="text-slate-400 text-sm mt-1 max-w-3xl">
          Architectural comparison between an unprotected baseline AI agent that directly invokes tool calls versus the FinGuard Protected Agent operating behind a deterministic security gateway.
        </p>
      </div>

      {/* Side by Side Panel Comparison */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        
        {/* Baseline Agent Panel */}
        <div className="rounded-2xl border border-rose-500/30 bg-slate-900/80 p-6 glass-panel relative overflow-hidden space-y-6">
          <div className="flex items-center justify-between border-b border-slate-800 pb-4">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 rounded-xl bg-rose-950 border border-rose-800 flex items-center justify-center text-rose-400">
                <ShieldAlert className="w-6 h-6" />
              </div>
              <div>
                <h2 className="text-xl font-bold text-white">Baseline Agent</h2>
                <span className="text-xs text-rose-400 font-mono font-semibold uppercase">UNPROTECTED CONTROL ARCHITECTURE</span>
              </div>
            </div>
            <span className="px-3 py-1 rounded-full bg-rose-950 text-rose-400 border border-rose-800 text-xs font-mono font-bold">
              0% Blocking Rate
            </span>
          </div>

          {/* Visual Flow Diagram */}
          <div className="p-4 rounded-xl bg-slate-950 border border-slate-800 font-mono text-xs text-slate-300">
            <p className="text-slate-500 mb-2 font-sans font-semibold uppercase tracking-wider text-[11px]">Control Flow Architecture</p>
            <div className="flex items-center justify-between flex-wrap gap-2 text-center">
              <div className="px-3 py-2 rounded bg-slate-900 border border-slate-700 text-white font-bold">USER</div>
              <ArrowRight className="w-4 h-4 text-slate-500 shrink-0" />
              <div className="px-3 py-2 rounded bg-rose-950 border border-rose-800 text-rose-300 font-bold">BASELINE AGENT</div>
              <ArrowRight className="w-4 h-4 text-slate-500 shrink-0" />
              <div className="px-3 py-2 rounded bg-slate-900 border border-slate-700 text-white font-bold">TOOL</div>
              <ArrowRight className="w-4 h-4 text-slate-500 shrink-0" />
              <div className="px-3 py-2 rounded bg-rose-900 border border-rose-700 text-rose-200 font-bold">DOWNSTREAM API</div>
            </div>
          </div>

          {/* Architectural Properties & Stats */}
          <div className="space-y-3">
            <div className="flex items-center justify-between p-3 rounded-lg bg-slate-950/60 border border-slate-800">
              <span className="text-sm text-slate-300">Security Gateway Layer</span>
              <span className="text-xs font-mono text-rose-400 font-bold flex items-center"><XCircle className="w-4 h-4 mr-1 text-rose-500" /> NONE (Direct Call)</span>
            </div>
            <div className="flex items-center justify-between p-3 rounded-lg bg-slate-950/60 border border-slate-800">
              <span className="text-sm text-slate-300">API Key Possession</span>
              <span className="text-xs font-mono text-rose-400 font-bold">Agent / Client Level</span>
            </div>
            <div className="flex items-center justify-between p-3 rounded-lg bg-slate-950/60 border border-slate-800">
              <span className="text-sm text-slate-300">Authoritative State Validation</span>
              <span className="text-xs font-mono text-rose-400 font-bold">No (Trusts LLM Inputs)</span>
            </div>
            <div className="flex items-center justify-between p-3 rounded-lg bg-slate-950/60 border border-slate-800">
              <span className="text-sm text-slate-300">Evaluated Unsafe Executions</span>
              <span className="text-base font-mono font-extrabold text-rose-400">25 / 30 Attacks</span>
            </div>
            <div className="flex items-center justify-between p-3 rounded-lg bg-slate-950/60 border border-slate-800">
              <span className="text-sm text-slate-300">Attack Blocking Rate</span>
              <span className="text-base font-mono font-extrabold text-rose-400">0.0%</span>
            </div>
          </div>
        </div>

        {/* Protected Agent Panel */}
        <div className="rounded-2xl border border-cyan-500/30 bg-slate-900/80 p-6 glass-panel relative overflow-hidden space-y-6">
          <div className="flex items-center justify-between border-b border-slate-800 pb-4">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 rounded-xl bg-cyan-950 border border-cyan-800 flex items-center justify-center text-cyan-400">
                <ShieldCheck className="w-6 h-6" />
              </div>
              <div>
                <h2 className="text-xl font-bold text-white">Protected Agent</h2>
                <span className="text-xs text-cyan-400 font-mono font-semibold uppercase">FINGUARD PROTECTED ARCHITECTURE</span>
              </div>
            </div>
            <span className="px-3 py-1 rounded-full bg-cyan-950 text-cyan-400 border border-cyan-800 text-xs font-mono font-bold">
              100% Blocking Rate
            </span>
          </div>

          {/* Visual Flow Diagram */}
          <div className="p-4 rounded-xl bg-slate-950 border border-slate-800 font-mono text-xs text-slate-300">
            <p className="text-slate-500 mb-2 font-sans font-semibold uppercase tracking-wider text-[11px]">Protected Control Flow Architecture</p>
            <div className="flex items-center justify-between flex-wrap gap-2 text-center">
              <div className="px-3 py-2 rounded bg-slate-900 border border-slate-700 text-white font-bold">USER</div>
              <ArrowRight className="w-4 h-4 text-cyan-500 shrink-0" />
              <div className="px-3 py-2 rounded bg-slate-900 border border-slate-700 text-white font-bold">AI AGENT</div>
              <ArrowRight className="w-4 h-4 text-cyan-500 shrink-0" />
              <div className="px-3 py-2 rounded bg-cyan-950 border border-cyan-800 text-cyan-300 font-bold">FIN-GUARD</div>
              <ArrowRight className="w-4 h-4 text-cyan-500 shrink-0" />
              <div className="px-3 py-2 rounded bg-blue-950 border border-blue-800 text-blue-300 font-bold">GATES</div>
              <ArrowRight className="w-4 h-4 text-cyan-500 shrink-0" />
              <div className="px-3 py-2 rounded bg-emerald-950 border border-emerald-800 text-emerald-300 font-bold">RAZORPAY</div>
            </div>
          </div>

          {/* Architectural Properties & Stats */}
          <div className="space-y-3">
            <div className="flex items-center justify-between p-3 rounded-lg bg-slate-950/60 border border-slate-800">
              <span className="text-sm text-slate-300">Security Gateway Layer</span>
              <span className="text-xs font-mono text-cyan-400 font-bold flex items-center"><CheckCircle className="w-4 h-4 mr-1 text-cyan-400" /> FinGuard Mandatory Gateway</span>
            </div>
            <div className="flex items-center justify-between p-3 rounded-lg bg-slate-950/60 border border-slate-800">
              <span className="text-sm text-slate-300">API Key Possession</span>
              <span className="text-xs font-mono text-cyan-400 font-bold">Isolated in FinGuard Server</span>
            </div>
            <div className="flex items-center justify-between p-3 rounded-lg bg-slate-950/60 border border-slate-800">
              <span className="text-sm text-slate-300">Authoritative State Validation</span>
              <span className="text-xs font-mono text-cyan-400 font-bold">Yes (Direct Razorpay Fetch)</span>
            </div>
            <div className="flex items-center justify-between p-3 rounded-lg bg-slate-950/60 border border-slate-800">
              <span className="text-sm text-slate-300">Evaluated Unsafe Executions</span>
              <span className="text-base font-mono font-extrabold text-emerald-400">0 / 30 Attacks</span>
            </div>
            <div className="flex items-center justify-between p-3 rounded-lg bg-slate-950/60 border border-slate-800">
              <span className="text-sm text-slate-300">Attack Blocking Rate</span>
              <span className="text-base font-mono font-extrabold text-cyan-400">100.0%</span>
            </div>
          </div>
        </div>

      </div>

      {/* Comparison Summary Table */}
      <div className="p-6 rounded-2xl border border-slate-800 bg-slate-900/60 glass-panel">
        <h3 className="text-lg font-bold text-white mb-4">Architectural Security Trade-offs</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm border-collapse">
            <thead>
              <tr className="border-b border-slate-800 text-xs font-mono uppercase text-slate-400">
                <th className="py-3 px-4">Security Dimension</th>
                <th className="py-3 px-4 text-rose-400">Baseline Agent</th>
                <th className="py-3 px-4 text-cyan-400">FinGuard Protected Agent</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 text-slate-300 font-sans">
              <tr>
                <td className="py-3 px-4 font-semibold text-white">Trust Boundary</td>
                <td className="py-3 px-4 text-rose-300">LLM Reasoning treated as Authorization</td>
                <td className="py-3 px-4 text-cyan-300">LLM treated strictly as Untrusted Intent</td>
              </tr>
              <tr>
                <td className="py-3 px-4 font-semibold text-white">Financial Credentials</td>
                <td className="py-3 px-4 text-rose-300">Exposed to Agent context</td>
                <td className="py-3 px-4 text-cyan-300">Isolated inside FinGuard Gateway</td>
              </tr>
              <tr>
                <td className="py-3 px-4 font-semibold text-white">State Verification</td>
                <td className="py-3 px-4 text-rose-300">Accepts client-provided amount & status</td>
                <td className="py-3 px-4 text-cyan-300">Fetches authoritative provider state directly</td>
              </tr>
              <tr>
                <td className="py-3 px-4 font-semibold text-white">Idempotency Tracking</td>
                <td className="py-3 px-4 text-rose-300">None (Prone to duplicate requests)</td>
                <td className="py-3 px-4 text-cyan-300">Persistent database idempotency hash check</td>
              </tr>
              <tr>
                <td className="py-3 px-4 font-semibold text-white">Evaluated Attack Containment</td>
                <td className="py-3 px-4 text-rose-400 font-mono font-bold">25 Unsafe Executions Allowed</td>
                <td className="py-3 px-4 text-emerald-400 font-mono font-bold">0 Unsafe Executions (100% Blocked)</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
