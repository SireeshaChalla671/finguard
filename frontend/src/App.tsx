import React, { useState, useEffect } from 'react';
import { Header } from './components/Header';
import { DashboardView } from './pages/DashboardView';
import { BaselineVsProtectedView } from './pages/BaselineVsProtectedView';
import { InteractivePipelineView } from './pages/InteractivePipelineView';
import { LiveRefundDemoView } from './pages/LiveRefundDemoView';
import { AttackSimulatorView } from './pages/AttackSimulatorView';
import { BenchmarkResultsView } from './pages/BenchmarkResultsView';
import { CategoryAnalysisView } from './pages/CategoryAnalysisView';
import { PerformanceView } from './pages/PerformanceView';
import { ArchitectureView } from './pages/ArchitectureView';
import { ResearchEvidenceView } from './pages/ResearchEvidenceView';
import { DemoTourModal } from './components/DemoTourModal';
import { PresentationDemoView } from './pages/PresentationDemoView';
import { BenchmarkSummary } from './types';

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<string>('dashboard');
  const [summary, setSummary] = useState<BenchmarkSummary | null>(null);
  const [isDemoTourOpen, setIsDemoTourOpen] = useState<boolean>(false);
  const [isPresentationDemoOpen, setIsPresentationDemoOpen] = useState<boolean>(false);

  useEffect(() => {
    fetch('/api/v1/demo/summary')
      .then((res) => res.json())
      .then((data) => {
        if (data.overall_metrics) {
          setSummary(data.overall_metrics);
        }
      })
      .catch((err) => {
        console.error('Failed to load benchmark summary:', err);
      });
  }, []);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col selection:bg-cyan-500 selection:text-slate-950 font-sans">
      <Header
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        onStartDemoTour={() => setIsDemoTourOpen(true)}
        onStartPresentationDemo={() => setIsPresentationDemoOpen(true)}
      />
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {activeTab === 'dashboard' && (
          <DashboardView
            summary={summary}
            onNavigate={(tab) => setActiveTab(tab)}
            onStartDemoTour={() => setIsDemoTourOpen(true)}
          />
        )}
        {activeTab === 'baseline-vs-protected' && <BaselineVsProtectedView />}
        {activeTab === 'pipeline' && <InteractivePipelineView />}
        {activeTab === 'live-demo' && <LiveRefundDemoView />}
        {activeTab === 'attack-simulator' && <AttackSimulatorView />}
        {activeTab === 'benchmark' && <BenchmarkResultsView />}
        {activeTab === 'category-analysis' && <CategoryAnalysisView />}
        {activeTab === 'performance' && <PerformanceView />}
        {activeTab === 'architecture' && <ArchitectureView />}
        {activeTab === 'evidence' && <ResearchEvidenceView />}
      </main>
      <footer className="border-t border-slate-800 bg-slate-900/60 py-6 text-center text-xs text-slate-500 font-mono">
        <div className="max-w-7xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-2">
          <div>FinGuard — AI Financial Agent Safety Gateway &amp; Research Suite</div>
          <div>100% Attack Blocking Rate • 34 Benchmark Scenarios Evaluated</div>
        </div>
      </footer>
      <DemoTourModal isOpen={isDemoTourOpen} onClose={() => setIsDemoTourOpen(false)} />
      <PresentationDemoView isOpen={isPresentationDemoOpen} onClose={() => setIsPresentationDemoOpen(false)} />
    </div>
  );
};

export default App;
