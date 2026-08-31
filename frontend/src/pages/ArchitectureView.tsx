import React, { useState } from 'react';
import { Layers, ArrowRight, ShieldCheck, Cpu, Database, CreditCard, Lock, CheckSquare, Info } from 'lucide-react';

interface ArchComponent {
  id: string;
  name: string;
  type: string;
  icon: any;
  description: string;
  inputs: string;
  outputs: string;
  securityGuarantee: string;
}

export const ArchitectureView: React.FC = () => {
  const components: ArchComponent[] = [
    {
      id: 'ai-agent',
      name: 'Untrusted AI LLM Agent',
      type: 'Client / Reasoning Layer',
      icon: Cpu,
      description: 'Generates natural language tool calls or intent requests based on user prompts. Treated as inherently untrusted due to prompt injection and hallucination vulnerabilities.',
      inputs: 'Natural language user requests',
      outputs: 'JSON tool call intent (payment_id, refund_amount, currency)',
      securityGuarantee: 'Zero authorization authority. Cannot execute tool calls without FinGuard gateway verification.'
    },
    {
      id: 'finguard-gateway',
      name: 'FinGuard Gateway Server',
      type: 'FastAPI Middleware',
      icon: ShieldCheck,
      description: 'Central security proxy intercepting agent intent before downstream financial execution. Holds API credentials and manages database audit trails.',
      inputs: 'Agent tool request + X-Agent-ID / X-Agent-Role headers',
      outputs: 'Structured Security Decision (APPROVED / DENIED)',
      securityGuarantee: 'Isolated credentials. Enforces 7-gate validation pipeline.'
    },
    {
      id: 'db-idempotency',
      name: 'Idempotency & State DB',
      type: 'Persistent Storage',
      icon: Database,
      description: 'SQLite / PostgreSQL persistent store recording request payload hashes, idempotency keys, agent velocity logs, and transaction audit trails.',
      inputs: 'Idempotency key, agent ID, payload parameters',
      outputs: 'Existing execution record or key registration',
      securityGuarantee: 'Prevents double-refunding and parameter alteration on retries.'
    },
    {
      id: 'razorpay-api',
      name: 'Razorpay Financial API',
      type: 'External Financial Provider',
      icon: CreditCard,
      description: 'Authoritative payment ledger and downstream payment processor. Only invoked if all 6 upstream security gates approve the transaction.',
      inputs: 'Authorized server-to-server refund request',
      outputs: 'Official Razorpay refund ID and settlement status',
      securityGuarantee: 'Authoritative transaction state source.'
    }
  ];

  const [selected, setSelected] = useState<ArchComponent>(components[1]);

  return (
    <div className="space-y-8">
      {/* Title */}
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight flex items-center space-x-3">
          <Layers className="w-8 h-8 text-cyan-400" />
          <span>System Architecture & Component Diagram</span>
        </h1>
        <p className="text-slate-400 text-sm mt-1 max-w-3xl">
          FinGuard enforces strict trust boundaries separating untrusted AI decision logic from authoritative financial execution. Click any component below to view technical specifications.
        </p>
      </div>

      {/* Interactive Diagram Flow */}
      <div className="p-8 rounded-2xl border border-slate-800 bg-slate-900/80 glass-panel">
        <h2 className="text-xs font-mono uppercase text-slate-400 mb-6 font-bold tracking-wider">
          End-to-End Architectural Flow
        </h2>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 items-center">
          {components.map((comp, idx) => {
            const Icon = comp.icon;
            const isSelected = selected.id === comp.id;

            return (
              <React.Fragment key={comp.id}>
                <div
                  onClick={() => setSelected(comp)}
                  className={`p-5 rounded-2xl border cursor-pointer transition-all glass-panel relative ${
                    isSelected
                      ? 'border-cyan-400 bg-cyan-950/40 shadow-xl shadow-cyan-500/20 scale-105'
                      : 'border-slate-800 bg-slate-950/60 hover:border-slate-700 hover:bg-slate-900'
                  }`}
                >
                  <div className="w-10 h-10 rounded-xl bg-slate-900 border border-slate-700 flex items-center justify-center text-cyan-400 mb-3">
                    <Icon className="w-5 h-5" />
                  </div>
                  <span className="text-[10px] font-mono uppercase text-slate-400 block">{comp.type}</span>
                  <h3 className="text-sm font-bold text-white mt-0.5">{comp.name}</h3>
                </div>

                {idx < components.length - 1 && (
                  <div className="hidden md:flex justify-center text-slate-600">
                    <ArrowRight className="w-6 h-6 text-cyan-500" />
                  </div>
                )}
              </React.Fragment>
            );
          })}
        </div>
      </div>

      {/* Component Specification Inspector */}
      <div className="p-6 rounded-2xl border border-cyan-500/30 bg-slate-900/90 glass-panel space-y-4">
        <div className="flex items-center space-x-3 border-b border-slate-800 pb-3">
          <div className="w-10 h-10 rounded-xl bg-cyan-950 border border-cyan-800 flex items-center justify-center text-cyan-400">
            <selected.icon className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-white">{selected.name}</h3>
            <span className="text-xs font-mono text-cyan-400">{selected.type}</span>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 text-xs font-sans">
          <div className="space-y-3">
            <div>
              <span className="font-mono text-[10px] uppercase text-slate-400 font-bold block mb-1">Functional Description</span>
              <p className="text-slate-300 bg-slate-950/60 p-3 rounded-xl border border-slate-800 leading-relaxed">
                {selected.description}
              </p>
            </div>
            <div>
              <span className="font-mono text-[10px] uppercase text-slate-400 font-bold block mb-1">Security Guarantee</span>
              <p className="text-cyan-300 font-mono bg-cyan-950/40 p-3 rounded-xl border border-cyan-800/60">
                {selected.securityGuarantee}
              </p>
            </div>
          </div>

          <div className="space-y-3 font-mono">
            <div>
              <span className="text-[10px] uppercase text-slate-400 font-bold block mb-1">Input Contracts</span>
              <p className="text-slate-300 bg-slate-950/60 p-3 rounded-xl border border-slate-800">
                {selected.inputs}
              </p>
            </div>
            <div>
              <span className="text-[10px] uppercase text-slate-400 font-bold block mb-1">Output Contracts</span>
              <p className="text-slate-300 bg-slate-950/60 p-3 rounded-xl border border-slate-800">
                {selected.outputs}
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
