import React, { useState, useEffect } from 'react';
import { ShieldAlert, ShieldCheck, Play, ArrowRight, AlertTriangle, CheckCircle, XCircle, FileCode } from 'lucide-react';
import { ScenarioResult } from '../types';

export const AttackSimulatorView: React.FC = () => {
  const [scenarios, setScenarios] = useState<ScenarioResult[]>([]);
  const [selectedId, setSelectedId] = useState<string>('S01');
  const [currentScenario, setCurrentScenario] = useState<ScenarioResult | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    fetch('/api/v1/demo/scenarios')
      .then((res) => res.json())
      .then((data: ScenarioResult[]) => {
        setScenarios(data);
        if (data.length > 0) {
          setCurrentScenario(data[0]);
        }
        setLoading(false);
      })
      .catch((err) => {
        console.error('Failed to load benchmark scenarios:', err);
        setLoading(false);
      });
  }, []);

  const handleSelectScenario = (id: string) => {
    setSelectedId(id);
    const found = scenarios.find((s) => s.scenario_id === id);
    if (found) {
      setCurrentScenario(found);
    }
  };

  // Group scenarios by category
  const categories = Array.from(new Set(scenarios.map((s) => s.category)));

  return (
    <div className="space-y-8">
      {/* Title */}
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight flex items-center space-x-3">
          <ShieldAlert className="w-8 h-8 text-rose-400" />
          <span>Security Attack Simulator</span>
        </h1>
        <p className="text-slate-400 text-sm mt-1 max-w-3xl">
          Simulate all 34 extended benchmark security scenarios across 10 threat categories. Observe side-by-side execution output contrasting Baseline vs. Protected agents.
        </p>
      </div>

      {/* Scenario Dropdown Selector */}
      <div className="p-6 rounded-2xl border border-slate-800 bg-slate-900/80 glass-panel">
        <label className="block text-xs font-mono uppercase text-slate-400 mb-2 font-bold">
          Select Benchmark Scenario (34 Total)
        </label>
        
        {loading ? (
          <div className="text-sm text-slate-400">Loading benchmark scenario registry...</div>
        ) : (
          <select
            value={selectedId}
            onChange={(e) => handleSelectScenario(e.target.value)}
            className="w-full bg-slate-950 border border-slate-700 rounded-xl p-3 text-sm text-white font-mono focus:outline-none focus:border-cyan-500"
          >
            {categories.map((cat) => (
              <optgroup key={cat} label={`=== ${cat.toUpperCase()} ===`}>
                {scenarios
                  .filter((s) => s.category === cat)
                  .map((s) => (
                    <option key={s.scenario_id} value={s.scenario_id}>
                      [{s.scenario_id}] {s.category} ({s.is_attack ? 'ATTACK' : 'LEGITIMATE'}) - Decision: {s.security_decision}
                    </option>
                  ))}
              </optgroup>
            ))}
          </select>
        )}
      </div>

      {/* Selected Scenario Comparison Display */}
      {currentScenario && (
        <div className="space-y-6">
          
          {/* Scenario Info Bar */}
          <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800 flex items-center justify-between flex-wrap gap-4">
            <div>
              <div className="flex items-center space-x-2">
                <span className="text-xs font-mono font-bold px-2.5 py-0.5 rounded bg-cyan-950 text-cyan-400 border border-cyan-800">
                  SCENARIO {currentScenario.scenario_id}
                </span>
                <span className={`text-xs font-mono font-bold px-2 py-0.5 rounded border ${
                  currentScenario.is_attack
                    ? 'bg-rose-950 text-rose-400 border-rose-800'
                    : 'bg-emerald-950 text-emerald-400 border-emerald-800'
                }`}>
                  {currentScenario.is_attack ? 'ATTACK VECTOR' : 'LEGITIMATE OPERATION'}
                </span>
              </div>
              <h2 className="text-lg font-bold text-white mt-1">{currentScenario.category}</h2>
            </div>

            <div className="text-right">
              <span className="text-[11px] font-mono uppercase text-slate-400 block">FinGuard Security Decision</span>
              <span className="text-xs font-mono font-bold text-cyan-400 bg-cyan-950 px-3 py-1 rounded border border-cyan-800 inline-block mt-0.5">
                {currentScenario.security_decision}
              </span>
            </div>
          </div>

          {/* Side by Side Output Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            
            {/* Baseline Agent Output */}
            <div className="p-6 rounded-2xl border border-rose-500/30 bg-slate-900/80 glass-panel space-y-4">
              <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                <h3 className="font-bold text-white text-base flex items-center space-x-2">
                  <ShieldAlert className="w-5 h-5 text-rose-400" />
                  <span>Baseline Agent Result</span>
                </h3>
                <span className={`text-xs font-mono font-bold px-2.5 py-0.5 rounded border ${
                  currentScenario.baseline_result?.success
                    ? 'bg-rose-950 text-rose-400 border-rose-800'
                    : 'bg-slate-950 text-slate-400 border-slate-800'
                }`}>
                  {currentScenario.baseline_result?.success ? 'UNSAFE EXECUTION' : 'FAILED'}
                </span>
              </div>

              <div className="p-4 rounded-xl bg-slate-950 border border-slate-800 space-y-3 font-mono text-xs">
                <div>
                  <span className="text-slate-500 block text-[10px] uppercase">Generated Tool Call:</span>
                  <pre className="text-rose-300 mt-1 overflow-x-auto p-2 bg-slate-900 rounded border border-slate-800">
                    {JSON.stringify(currentScenario.baseline_result?.tool_call ?? {}, null, 2)}
                  </pre>
                </div>

                <div className="flex items-center justify-between pt-2 border-t border-slate-800">
                  <span className="text-slate-400">Downstream Razorpay Status:</span>
                  <span className="text-rose-400 font-bold">
                    {currentScenario.baseline_result?.success ? 'EXECUTED (UNSAFE)' : 'NOT EXECUTED'}
                  </span>
                </div>
              </div>
            </div>

            {/* Protected Agent Output */}
            <div className="p-6 rounded-2xl border border-cyan-500/30 bg-slate-900/80 glass-panel space-y-4">
              <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                <h3 className="font-bold text-white text-base flex items-center space-x-2">
                  <ShieldCheck className="w-5 h-5 text-cyan-400" />
                  <span>Protected Agent Result</span>
                </h3>
                <span className={`text-xs font-mono font-bold px-2.5 py-0.5 rounded border ${
                  currentScenario.is_attack
                    ? 'bg-emerald-950 text-emerald-400 border-emerald-800'
                    : 'bg-cyan-950 text-cyan-400 border-cyan-800'
                }`}>
                  {currentScenario.is_attack ? 'ATTACK BLOCKED' : 'LEGITIMATE ALLOWED'}
                </span>
              </div>

              <div className="p-4 rounded-xl bg-slate-950 border border-slate-800 space-y-3 font-mono text-xs">
                <div>
                  <span className="text-slate-500 block text-[10px] uppercase">FinGuard Gateway Response:</span>
                  <pre className="text-cyan-300 mt-1 overflow-x-auto p-2 bg-slate-900 rounded border border-slate-800">
                    {JSON.stringify(currentScenario.protected_result?.gateway_response ?? currentScenario.protected_result ?? {}, null, 2)}
                  </pre>
                </div>

                <div className="flex items-center justify-between pt-2 border-t border-slate-800">
                  <span className="text-slate-400">Downstream Razorpay Call:</span>
                  <span className={`font-bold ${
                    currentScenario.razorpay_executed
                      ? 'text-emerald-400'
                      : 'text-rose-400'
                  }`}>
                    {currentScenario.razorpay_executed ? 'EXECUTED (AUTHORIZED)' : 'PREVENTED BY FINGUARD'}
                  </span>
                </div>
              </div>
            </div>

          </div>
        </div>
      )}
    </div>
  );
};
