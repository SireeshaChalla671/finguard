import React, { useState } from 'react';
import { Home, ShieldCheck, LayoutPanelTop, Cpu, AlertTriangle, FileText, RefreshCw, BookOpen, Menu, X } from 'lucide-react';

interface HeaderProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  onStartDemoTour: () => void;
  onStartPresentationDemo: () => void;
}

export const Header: React.FC<HeaderProps> = ({ activeTab, setActiveTab, onStartDemoTour, onStartPresentationDemo }) => {
  const [mobileOpen, setMobileOpen] = useState(false);
  const tabs = [
    { id: 'dashboard', label: 'Dashboard', icon: Home },
    { id: 'baseline-vs-protected', label: 'Baseline vs Protected', icon: ShieldCheck },
    { id: 'pipeline', label: 'Security Pipeline', icon: LayoutPanelTop },
    { id: 'live-demo', label: 'Live Refund Demo', icon: Cpu },
    { id: 'attack-simulator', label: 'Attack Simulator', icon: AlertTriangle },
    { id: 'benchmark', label: 'Benchmark Results', icon: FileText },
    { id: 'category-analysis', label: 'Category Analysis', icon: RefreshCw },
    { id: 'performance', label: 'Performance', icon: Cpu },
    { id: 'architecture', label: 'Architecture', icon: LayoutPanelTop },
    { id: 'evidence', label: 'Research Evidence', icon: BookOpen },
  ];

  return (
    <header className="bg-slate-900 border-b border-slate-800 py-4 px-6 flex items-center justify-between">
      <div className="flex items-center space-x-4">
        <h1 className="text-2xl font-extrabold text-cyan-400">FinGuard</h1>
        <span className="text-sm text-slate-400 font-medium">AI Financial Agent Safety Gateway</span>
      </div>

      {/* Desktop navigation */}
      <nav className="hidden md:flex space-x-2 overflow-x-auto">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`flex items-center px-3 py-1.5 rounded-lg text-sm font-mono transition-colors ${
              activeTab === tab.id
                ? 'bg-cyan-950 text-cyan-300 border border-cyan-700'
                : 'bg-slate-800 text-slate-400 hover:bg-slate-700'
            }`}
          >
            <tab.icon className="w-4 h-4 mr-1" />
            {tab.label}
          </button>
        ))}
      </nav>

      {/* Action buttons */}
      <div className="flex items-center space-x-2">
        <button
          onClick={onStartDemoTour}
          className="inline-flex items-center px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-mono text-sm transition-colors"
        >
          Start Demo Tour
        </button>
        <button
          onClick={onStartPresentationDemo}
          className="inline-flex items-center px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-mono text-sm transition-colors"
        >
          Start Presentation Demo
        </button>
      </div>

      {/* Mobile menu toggle */}
      <button
        className="md:hidden text-slate-300 hover:text-white"
        onClick={() => setMobileOpen(!mobileOpen)}
        aria-label="Toggle navigation"
      >
        {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
      </button>

      {/* Mobile navigation panel */}
      {mobileOpen && (
        <div className="absolute top-full left-0 w-full bg-slate-800 border-t border-slate-700 md:hidden">
          <nav className="flex flex-col p-2 space-y-1">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                onClick={() => {
                  setActiveTab(tab.id);
                  setMobileOpen(false);
                }}
                className={`px-4 py-2 text-left rounded ${
                  activeTab === tab.id ? 'bg-cyan-950 text-cyan-300' : 'text-slate-300 hover:bg-slate-700 hover:text-white'
                }`}
              >
                <tab.icon className="w-4 h-4 mr-1 inline" /> {tab.label}
              </button>
            ))}
            <button
              onClick={() => { onStartDemoTour(); setMobileOpen(false); }}
              className="px-4 py-2 text-left text-emerald-400 border border-emerald-400 rounded"
            >
              Start Demo Tour
            </button>
            <button
              onClick={() => { onStartPresentationDemo(); setMobileOpen(false); }}
              className="px-4 py-2 text-left text-indigo-400 border border-indigo-400 rounded"
            >
              Start Presentation Demo
            </button>
          </nav>
        </div>
      )}
    </header>
  );
};
