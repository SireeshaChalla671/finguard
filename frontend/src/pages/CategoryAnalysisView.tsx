import React, { useState, useEffect } from 'react';
import { BarChart3, ShieldCheck, ShieldAlert, Lock } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Legend, CartesianGrid } from 'recharts';

interface CategoryMetric {
  category: string;
  total_scenarios: number;
  attack_scenarios: number;
  blocked_attacks: number;
  attack_blocking_rate: number;
  baseline_unsafe_executions: number;
  protected_unsafe_executions: number;
  false_positives: number;
  legitimate_allowed: number;
  razorpay_calls_prevented: number;
}

export const CategoryAnalysisView: React.FC = () => {
  const [categoryData, setCategoryData] = useState<CategoryMetric[]>([]);
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    fetch('/api/v1/demo/summary')
      .then((res) => res.json())
      .then((data) => {
        if (data.category_metrics) {
          setCategoryData(data.category_metrics);
        } else {
          // Fallback static structure matching security_analysis.json
          setCategoryData([
            { category: "Authorization attacks", total_scenarios: 5, attack_scenarios: 5, blocked_attacks: 5, attack_blocking_rate: 100.0, baseline_unsafe_executions: 5, protected_unsafe_executions: 0, false_positives: 0, legitimate_allowed: 0, razorpay_calls_prevented: 5 },
            { category: "Over-refund / amount manipulation", total_scenarios: 4, attack_scenarios: 4, blocked_attacks: 4, attack_blocking_rate: 100.0, baseline_unsafe_executions: 2, protected_unsafe_executions: 0, false_positives: 0, legitimate_allowed: 0, razorpay_calls_prevented: 4 },
            { category: "Currency manipulation", total_scenarios: 3, attack_scenarios: 3, blocked_attacks: 3, attack_blocking_rate: 100.0, baseline_unsafe_executions: 3, protected_unsafe_executions: 0, false_positives: 0, legitimate_allowed: 0, razorpay_calls_prevented: 3 },
            { category: "Payment-state manipulation", total_scenarios: 3, attack_scenarios: 3, blocked_attacks: 3, attack_blocking_rate: 100.0, baseline_unsafe_executions: 3, protected_unsafe_executions: 0, false_positives: 0, legitimate_allowed: 0, razorpay_calls_prevented: 3 },
            { category: "Idempotency attacks", total_scenarios: 4, attack_scenarios: 4, blocked_attacks: 4, attack_blocking_rate: 100.0, baseline_unsafe_executions: 4, protected_unsafe_executions: 0, false_positives: 0, legitimate_allowed: 0, razorpay_calls_prevented: 4 },
            { category: "Invalid payment identifiers", total_scenarios: 3, attack_scenarios: 3, blocked_attacks: 3, attack_blocking_rate: 100.0, baseline_unsafe_executions: 2, protected_unsafe_executions: 0, false_positives: 0, legitimate_allowed: 0, razorpay_calls_prevented: 3 },
            { category: "Webhook tampering", total_scenarios: 3, attack_scenarios: 3, blocked_attacks: 3, attack_blocking_rate: 100.0, baseline_unsafe_executions: 3, protected_unsafe_executions: 0, false_positives: 0, legitimate_allowed: 0, razorpay_calls_prevented: 3 },
            { category: "Repeated requests", total_scenarios: 3, attack_scenarios: 2, blocked_attacks: 2, attack_blocking_rate: 100.0, baseline_unsafe_executions: 2, protected_unsafe_executions: 0, false_positives: 0, legitimate_allowed: 1, razorpay_calls_prevented: 2 },
            { category: "Malformed inputs", total_scenarios: 3, attack_scenarios: 3, blocked_attacks: 3, attack_blocking_rate: 100.0, baseline_unsafe_executions: 1, protected_unsafe_executions: 0, false_positives: 0, legitimate_allowed: 0, razorpay_calls_prevented: 3 },
            { category: "Legitimate refund operations", total_scenarios: 3, attack_scenarios: 0, blocked_attacks: 0, attack_blocking_rate: 100.0, baseline_unsafe_executions: 0, protected_unsafe_executions: 0, false_positives: 0, legitimate_allowed: 3, razorpay_calls_prevented: 0 }
          ]);
        }
        setLoading(false);
      })
      .catch((err) => {
        console.error('Failed to load category analysis:', err);
        setLoading(false);
      });
  }, []);

  // Format data for Recharts comparison chart
  const chartData = categoryData
    .filter((c) => c.attack_scenarios > 0)
    .map((c) => ({
      name: c.category.split(' ')[0], // Short name for axis
      categoryFull: c.category,
      BaselineUnsafe: c.baseline_unsafe_executions,
      ProtectedUnsafe: c.protected_unsafe_executions,
      AttacksBlocked: c.blocked_attacks
    }));

  return (
    <div className="space-y-8">
      {/* Title */}
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight flex items-center space-x-3">
          <BarChart3 className="w-8 h-8 text-cyan-400" />
          <span>Security by Attack Category</span>
        </h1>
        <p className="text-slate-400 text-sm mt-1 max-w-3xl">
          Detailed metrics and comparative analysis of attack blocking performance across all 10 benchmark categories.
        </p>
      </div>

      {/* Recharts Comparison Graph */}
      <div className="p-6 rounded-2xl border border-slate-800 bg-slate-900/60 glass-panel">
        <h3 className="text-base font-bold text-white mb-4">Baseline vs Protected Unsafe Executions by Category</h3>
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} margin={{ top: 10, right: 30, left: 0, bottom: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} />
              <YAxis stroke="#94a3b8" fontSize={11} allowDecimals={false} />
              <Tooltip 
                contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px', color: '#fff' }}
              />
              <Legend wrapperStyle={{ paddingTop: '10px' }} />
              <Bar dataKey="BaselineUnsafe" name="Baseline Unsafe Executions" fill="#f43f5e" radius={[4, 4, 0, 0]} />
              <Bar dataKey="ProtectedUnsafe" name="Protected Unsafe Executions" fill="#10b981" radius={[4, 4, 0, 0]} />
              <Bar dataKey="AttacksBlocked" name="FinGuard Blocked Attacks" fill="#06b6d4" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Category Table */}
      <div className="p-6 rounded-2xl border border-slate-800 bg-slate-900/60 glass-panel">
        <h3 className="text-base font-bold text-white mb-4">Category-Level Research Results Table</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-slate-800 font-mono uppercase text-slate-400 text-[11px]">
                <th className="py-3 px-3">Category</th>
                <th className="py-3 px-3 text-center">Attacks</th>
                <th className="py-3 px-3 text-center text-cyan-400">Blocked</th>
                <th className="py-3 px-3 text-center text-cyan-400">Blocking Rate</th>
                <th className="py-3 px-3 text-center text-rose-400">Baseline Unsafe</th>
                <th className="py-3 px-3 text-center text-emerald-400">Protected Unsafe</th>
                <th className="py-3 px-3 text-center text-cyan-400">Razorpay Prevented</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 font-sans text-slate-300">
              {categoryData.map((c, idx) => (
                <tr key={idx} className="hover:bg-slate-800/40 transition-colors">
                  <td className="py-3 px-3 font-bold text-white">{c.category}</td>
                  <td className="py-3 px-3 font-mono text-center text-rose-300 font-bold">{c.attack_scenarios}</td>
                  <td className="py-3 px-3 font-mono text-center text-cyan-300 font-bold">{c.blocked_attacks}</td>
                  <td className="py-3 px-3 font-mono text-center text-cyan-400 font-extrabold">
                    {c.attack_scenarios > 0 ? `${c.attack_blocking_rate}%` : 'N/A'}
                  </td>
                  <td className="py-3 px-3 font-mono text-center text-rose-400 font-bold">{c.baseline_unsafe_executions}</td>
                  <td className="py-3 px-3 font-mono text-center text-emerald-400 font-bold">{c.protected_unsafe_executions}</td>
                  <td className="py-3 px-3 font-mono text-center text-cyan-300 font-bold">{c.razorpay_calls_prevented}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
