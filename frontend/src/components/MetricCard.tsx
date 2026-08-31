import React from 'react';
import { LucideIcon } from 'lucide-react';

interface MetricCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon?: LucideIcon;
  variant?: 'cyan' | 'emerald' | 'rose' | 'amber' | 'blue' | 'slate';
}

export const MetricCard: React.FC<MetricCardProps> = ({
  title,
  value,
  subtitle,
  icon: Icon,
  variant = 'cyan'
}) => {
  const variantStyles = {
    cyan: 'border-cyan-500/30 text-cyan-400 bg-cyan-950/20 shadow-cyan-500/5',
    emerald: 'border-emerald-500/30 text-emerald-400 bg-emerald-950/20 shadow-emerald-500/5',
    rose: 'border-rose-500/30 text-rose-400 bg-rose-950/20 shadow-rose-500/5',
    amber: 'border-amber-500/30 text-amber-400 bg-amber-950/20 shadow-amber-500/5',
    blue: 'border-blue-500/30 text-blue-400 bg-blue-950/20 shadow-blue-500/5',
    slate: 'border-slate-700/50 text-slate-300 bg-slate-900/40 shadow-slate-900/5',
  };

  return (
    <div className={`p-4 rounded-xl border glass-panel glass-panel-hover shadow-lg ${variantStyles[variant]} relative overflow-hidden flex flex-col justify-between`}>
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs uppercase font-mono tracking-wider text-slate-400">{title}</p>
          <p className="text-2xl sm:text-3xl font-extrabold text-white mt-1 tracking-tight font-mono">{value}</p>
        </div>
        {Icon && (
          <div className={`p-2.5 rounded-lg border border-current opacity-80`}>
            <Icon className="w-5 h-5" />
          </div>
        )}
      </div>
      {subtitle && (
        <p className="text-xs text-slate-400 mt-2 border-t border-slate-800/80 pt-1.5 font-sans">{subtitle}</p>
      )}
    </div>
  );
};
