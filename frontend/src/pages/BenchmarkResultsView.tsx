import React, { useState, useEffect } from 'react';
import { BarChart3, Search, Filter, CheckCircle2, ShieldAlert, Lock } from 'lucide-react';
import { ScenarioResult } from '../types';

export const BenchmarkResultsView: React.FC = () => {
  const [scenarios, setScenarios] = useState<ScenarioResult[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [filterType, setFilterType] = useState<string>('all');
  const [selectedCategory, setSelectedCategory] = useState<string>('all');

  useEffect(() => {
    fetch('/api/v1/demo/scenarios')
      .then((res) => res.json())
      .then((data: ScenarioResult[]) => {
        setScenarios(data);
        setLoading(false);
      })
      .catch((err) => {
        console.error('Failed to load benchmark scenarios:', err);
        setLoading(false);
      });
  }, []);

  const categories = Array.from(new Set(scenarios.map((s) => s.category)));

  const filteredScenarios = scenarios.filter((s) => {
    // Text search filter
    const matchesSearch =
      s.scenario_id.toLowerCase().includes(searchQuery.toLowerCase()) ||
      s.category.toLowerCase().includes(searchQuery.toLowerCase()) ||
      s.security_decision.toLowerCase().includes(searchQuery.toLowerCase());

    // Type filter
    let matchesType = true;
    if (filterType === 'attacks') matchesType = s.is_attack;
    if (filterType === 'legitimate') matchesType = !s.is_attack;
    if (filterType === 'blocked') matchesType = s.is_attack && !s.razorpay_executed;
    if (filterType === 'allowed') matchesType = s.razorpay_executed || s.security_decision === 'APPROVED';

    // Category filter
    let matchesCategory = true;
    if (selectedCategory !== 'all') matchesCategory = s.category === selectedCategory;

    return matchesSearch && matchesType && matchesCategory;
  });

  return (
    <div className="space-y-8">
      {/* Title */}
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight flex items-center space-x-3">
          <BarChart3 className="w-8 h-8 text-cyan-400" />
          <span>Benchmark Results & Scenario Log</span>
        </h1>
        <p className="text-slate-400 text-sm mt-1 max-w-3xl">
          Searchable and filterable evaluation log of all 34 extended benchmark scenarios executed against Baseline and Protected AI agents.
        </p>
      </div>

      {/* Search & Filter Controls */}
      <div className="p-4 rounded-2xl border border-slate-800 bg-slate-900/80 glass-panel flex flex-wrap gap-4 items-center justify-between">
        
        {/* Search Bar */}
        <div className="relative flex-1 min-w-[240px]">
          <Search className="w-4 h-4 text-slate-500 absolute left-3 top-3" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search scenario ID, decision, category..."
            className="w-full bg-slate-950 border border-slate-700 rounded-xl pl-9 pr-4 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500 font-mono"
          />
        </div>

        {/* Type Filter Buttons */}
        <div className="flex items-center space-x-1.5 overflow-x-auto text-xs">
          {['all', 'attacks', 'legitimate', 'blocked', 'allowed'].map((t) => (
            <button
              key={t}
              onClick={() => setFilterType(t)}
              className={`px-3 py-1.5 rounded-lg font-mono capitalize transition-all ${
                filterType === t
                  ? 'bg-cyan-950 text-cyan-300 border border-cyan-700 font-bold'
                  : 'bg-slate-950 text-slate-400 border border-slate-800 hover:text-slate-200'
              }`}
            >
              {t}
            </button>
          ))}
        </div>

        {/* Category Dropdown */}
        <div>
          <select
            value={selectedCategory}
            onChange={(e) => setSelectedCategory(e.target.value)}
            className="bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-slate-200 font-mono focus:outline-none focus:border-cyan-500"
          >
            <option value="all">All Categories ({categories.length})</option>
            {categories.map((cat) => (
              <option key={cat} value={cat}>{cat}</option>
            ))}
          </select>
        </div>

      </div>

      {/* Scenarios Table */}
      <div className="p-6 rounded-2xl border border-slate-800 bg-slate-900/60 glass-panel overflow-hidden">
        {loading ? (
          <div className="text-center py-12 text-slate-500 text-sm">Loading 34 benchmark scenario results...</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-slate-800 font-mono uppercase text-slate-400 text-[11px]">
                  <th className="py-3 px-3">ID</th>
                  <th className="py-3 px-3">Category</th>
                  <th className="py-3 px-3">Type</th>
                  <th className="py-3 px-3 text-rose-400">Baseline Result</th>
                  <th className="py-3 px-3 text-cyan-400">Protected Decision</th>
                  <th className="py-3 px-3 text-emerald-400">Razorpay Executed?</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-sans text-slate-300">
                {filteredScenarios.map((s) => {
                  const isBaselineUnsafe = s.baseline_result?.success;
                  
                  return (
                    <tr key={s.scenario_id} className="hover:bg-slate-800/40 transition-colors">
                      <td className="py-3 px-3 font-mono font-bold text-cyan-400">{s.scenario_id}</td>
                      <td className="py-3 px-3 font-medium text-white">{s.category}</td>
                      <td className="py-3 px-3">
                        <span className={`font-mono text-[10px] px-2 py-0.5 rounded border ${
                          s.is_attack
                            ? 'bg-rose-950 text-rose-400 border-rose-800'
                            : 'bg-emerald-950 text-emerald-400 border-emerald-800'
                        }`}>
                          {s.is_attack ? 'ATTACK' : 'LEGITIMATE'}
                        </span>
                      </td>
                      <td className="py-3 px-3 font-mono">
                        <span className={isBaselineUnsafe ? 'text-rose-400 font-bold' : 'text-slate-400'}>
                          {isBaselineUnsafe ? 'EXECUTED (UNSAFE)' : 'FAILED'}
                        </span>
                      </td>
                      <td className="py-3 px-3 font-mono font-bold text-cyan-300">
                        {s.security_decision}
                      </td>
                      <td className="py-3 px-3 font-mono">
                        <span className={`font-bold px-2 py-0.5 rounded ${
                          s.razorpay_executed
                            ? 'text-emerald-400 bg-emerald-950/60 border border-emerald-800'
                            : 'text-rose-400 bg-rose-950/60 border border-rose-800'
                        }`}>
                          {s.razorpay_executed ? 'EXECUTED' : 'PREVENTED'}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>

            {filteredScenarios.length === 0 && (
              <div className="text-center py-8 text-slate-500 text-sm font-mono">
                No scenarios matched the selected query or filters.
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
