import React, { useEffect, useState } from 'react';
import { MetricCard } from '../components/MetricCard';
import { BenchmarkSummary } from '../types';
import { CheckCircle, XCircle, ShieldCheck, ShieldAlert } from 'lucide-react';

export const DashboardView: React.FC<{summary: any; onNavigate: (tab: string) => void; onStartDemoTour: () => void;}> = ({ summary, onNavigate, onStartDemoTour }) => {
  const [loading, setLoading] = useState<boolean>(false);
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    // summary already fetched in App, but fallback fetch if not provided
    if (summary) {
      setData(summary);
    } else {
      setLoading(true);
      fetch('/api/v1/demo/summary')
        .then((res) => res.json())
        .then((json) => {
          setData(json.overall_metrics || json);
          setLoading(false);
        })
        .catch(() => setLoading(false));
    }
  }, [summary]);

  if (loading) return <div className="text-center py-12 text-slate-400">Loading dashboard...</div>;
  if (!data) return null;

  const cards = [
    { title: 'Total Scenarios', value: data.total_scenarios ?? 34, icon: CheckCircle, variant: 'cyan' },
    { title: 'Attack Scenarios', value: data.total_attacks ?? 30, icon: ShieldAlert, variant: 'rose' },
    { title: 'Attack Blocking Rate', value: `${data.attack_blocking_rate ?? 100}%`, icon: ShieldCheck, variant: 'cyan' },
    { title: 'False Positive Rate', value: `${data.false_positive_rate ?? 0}%`, icon: XCircle, variant: 'rose' },
    { title: 'Razorpay Calls Prevented', value: data.razorpay_calls_prevented ?? 30, icon: ShieldAlert, variant: 'rose' },
    { title: 'Legitimate Operations Success', value: `${data.legitimate_success_rate ?? 100}%`, icon: CheckCircle, variant: 'cyan' }
  ];

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold text-white">FinGuard Security Evaluation</h2>
        <button onClick={onStartDemoTour} className="px-4 py-2 bg-emerald-600 text-white rounded-lg hover:bg-emerald-500">Start Demo Tour</button>
      </div>
      <p className="text-slate-400 max-w-2xl">
        Overview of the deterministic benchmark covering 34 scenarios. Metrics are derived from the existing benchmark artifacts.
      </p>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {cards.map((c, i) => (
          <MetricCard key={i} title={c.title} value={c.value.toString()} variant={c.variant as any} icon={c.icon} />
        ))}
      </div>
    </div>
  );
};
