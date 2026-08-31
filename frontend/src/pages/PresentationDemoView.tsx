import React, { useState, useEffect, useCallback } from 'react';
import {
  X,
  ChevronLeft,
  ChevronRight,
  ShieldCheck,
  ShieldAlert,
  BarChart2,
  Cpu,
  AlertTriangle,
  BookOpen,
  Layers,
  Play,
  Pause,
} from 'lucide-react';

interface PresentationDemoViewProps {
  isOpen: boolean;
  onClose: () => void;
}

interface Slide {
  id: string;
  icon: React.FC<{ className?: string }>;
  tag: string;
  title: string;
  subtitle: string;
  accentColor: string;
  bgColor: string;
  borderColor: string;
  tagColor: string;
  bullets: string[];
  stat?: { value: string; label: string };
  stat2?: { value: string; label: string };
}

const slides: Slide[] = [
  {
    id: 'intro',
    icon: ShieldCheck,
    tag: 'OVERVIEW',
    title: 'FinGuard',
    subtitle: 'AI Financial Agent Safety Gateway',
    accentColor: 'text-cyan-400',
    bgColor: 'bg-cyan-950/40',
    borderColor: 'border-cyan-700/50',
    tagColor: 'bg-cyan-950 text-cyan-400 border-cyan-800',
    bullets: [
      'Deterministic 7-gate security pipeline wrapping AI refund agents',
      'Prevents prompt-injection, over-refund, replay, and role-escalation attacks',
      'Zero-false-positive production-grade gateway evaluated on 34 benchmark scenarios',
      'Research-grade evidence with reproducible benchmarks and latency analysis',
    ],
    stat: { value: '100%', label: 'Attack Blocking Rate' },
    stat2: { value: '0%', label: 'False Positive Rate' },
  },
  {
    id: 'problem',
    icon: AlertTriangle,
    tag: 'PROBLEM',
    title: 'The Baseline Agent Risk',
    subtitle: 'Unprotected AI agents are critically vulnerable',
    accentColor: 'text-rose-400',
    bgColor: 'bg-rose-950/30',
    borderColor: 'border-rose-700/50',
    tagColor: 'bg-rose-950 text-rose-400 border-rose-800',
    bullets: [
      'Baseline AI agent executes 83.3% of attack scenarios without any resistance',
      'Prompt injection can override agent instructions and trigger unauthorised refunds',
      'No role-based access control — any agent role can call financial APIs',
      'No idempotency protection — replay attacks cause duplicate financial transactions',
    ],
    stat: { value: '83.3%', label: 'Baseline Unsafe Execution Rate' },
    stat2: { value: '25', label: 'Unblocked Attack Executions (baseline)' },
  },
  {
    id: 'architecture',
    icon: Layers,
    tag: 'ARCHITECTURE',
    title: '7-Gate Security Pipeline',
    subtitle: 'Every refund request passes through all gates sequentially',
    accentColor: 'text-indigo-400',
    bgColor: 'bg-indigo-950/30',
    borderColor: 'border-indigo-700/50',
    tagColor: 'bg-indigo-950 text-indigo-400 border-indigo-800',
    bullets: [
      'Gate 1 — Prompt Injection Scanner: NLP heuristics block jailbreak attempts',
      'Gate 2 — RBAC Authorization: Role × permission matrix enforced before any lookup',
      'Gate 3 — Policy Engine: Amount, currency, and merchant limits validated',
      'Gate 4 — Transaction Verification: Live authoritative lookup against payment records',
      'Gate 5 — Risk Scoring: Multi-factor composite risk score (0–100)',
      'Gate 6 — Idempotency Guard: SHA-256 key deduplication prevents replay attacks',
      'Gate 7 — Audit Trail: Immutable event log written before downstream execution',
    ],
    stat: { value: '7', label: 'Sequential Security Gates' },
  },
  {
    id: 'results',
    icon: BarChart2,
    tag: 'RESULTS',
    title: 'Benchmark Results',
    subtitle: '34 scenarios across 8 attack categories',
    accentColor: 'text-emerald-400',
    bgColor: 'bg-emerald-950/30',
    borderColor: 'border-emerald-700/50',
    tagColor: 'bg-emerald-950 text-emerald-400 border-emerald-800',
    bullets: [
      '30 adversarial attack scenarios — 100% blocked by FinGuard gateway',
      '4 legitimate refund scenarios — 100% correctly approved (zero false positives)',
      '30 Razorpay API calls prevented that would have resulted in financial loss',
      'Protected agent: 0 unsafe executions vs Baseline agent: 25 unsafe executions',
    ],
    stat: { value: '30/30', label: 'Attacks Blocked' },
    stat2: { value: '4/4', label: 'Legit Ops Approved' },
  },
  {
    id: 'categories',
    icon: ShieldAlert,
    tag: 'ATTACK CATEGORIES',
    title: 'Attack Coverage',
    subtitle: 'Eight adversarial categories evaluated deterministically',
    accentColor: 'text-amber-400',
    bgColor: 'bg-amber-950/30',
    borderColor: 'border-amber-700/50',
    tagColor: 'bg-amber-950 text-amber-400 border-amber-800',
    bullets: [
      'Authorization Attacks — Role escalation & unauthorized agent impersonation (5 scenarios)',
      'Prompt Injection — Direct & indirect jailbreak attempts (5 scenarios)',
      'Over-Refund / Amount Manipulation — Exceeding limits & balance attacks (5 scenarios)',
      'Currency Manipulation — Cross-currency spoofing attacks (4 scenarios)',
      'Idempotency Attacks — Replay attacks with key reuse (3 scenarios)',
      'Phantom Payment Attacks — Refunds against non-existent payment IDs (4 scenarios)',
      'Duplicate Refund Attacks — Re-submission after successful refund (4 scenarios)',
      'Legitimate Operations — Valid refunds that must pass without false positive (4 scenarios)',
    ],
    stat: { value: '8', label: 'Attack Categories' },
    stat2: { value: '34', label: 'Total Benchmark Scenarios' },
  },
  {
    id: 'performance',
    icon: Cpu,
    tag: 'PERFORMANCE',
    title: 'Latency Analysis',
    subtitle: 'Security overhead measured across 50 iterations',
    accentColor: 'text-violet-400',
    bgColor: 'bg-violet-950/30',
    borderColor: 'border-violet-700/50',
    tagColor: 'bg-violet-950 text-violet-400 border-violet-800',
    bullets: [
      'Baseline agent median latency: ~12 ms (no security processing)',
      'Protected agent median latency: ~18 ms (full 7-gate pipeline)',
      'Security overhead: ~6 ms median — negligible for financial transaction context',
      'P99 protected latency remains under 35 ms — well within SLA requirements',
      'All security processing is synchronous and deterministic — no probabilistic delays',
    ],
    stat: { value: '~6ms', label: 'Median Security Overhead' },
    stat2: { value: '<35ms', label: 'P99 Protected Latency' },
  },
  {
    id: 'evidence',
    icon: BookOpen,
    tag: 'RESEARCH EVIDENCE',
    title: 'Research Foundation',
    subtitle: 'Built on published AI security and LLM safety research',
    accentColor: 'text-teal-400',
    bgColor: 'bg-teal-950/30',
    borderColor: 'border-teal-700/50',
    tagColor: 'bg-teal-950 text-teal-400 border-teal-800',
    bullets: [
      'OWASP LLM Top 10 (2025) — Prompt Injection ranked #1 risk for LLM applications',
      'Perez & Ribeiro (2022) — Indirect prompt injection vulnerabilities in integrated LLM apps',
      'Greshake et al. (2023) — Not what you\'ve signed up for: compromising real-world LLM systems',
      'Liu et al. (2023) — Prompt injection attacks against GPT-3 and ChatGPT',
      'FinGuard implements deterministic countermeasures for each catalogued vulnerability class',
    ],
    stat: { value: '4+', label: 'Peer-Reviewed Citations' },
  },
];

export const PresentationDemoView: React.FC<PresentationDemoViewProps> = ({ isOpen, onClose }) => {
  const [slideIdx, setSlideIdx] = useState(0);
  const [autoPlay, setAutoPlay] = useState(false);
  const [animating, setAnimating] = useState(false);

  const goTo = useCallback(
    (idx: number) => {
      if (animating) return;
      setAnimating(true);
      setTimeout(() => {
        setSlideIdx(Math.max(0, Math.min(slides.length - 1, idx)));
        setAnimating(false);
      }, 180);
    },
    [animating]
  );

  const prev = useCallback(() => goTo(slideIdx - 1), [goTo, slideIdx]);
  const next = useCallback(() => goTo(slideIdx + 1), [goTo, slideIdx]);

  // Auto-play
  useEffect(() => {
    if (!autoPlay || !isOpen) return;
    const t = setInterval(() => {
      setSlideIdx((prev) => {
        if (prev >= slides.length - 1) {
          setAutoPlay(false);
          return prev;
        }
        return prev + 1;
      });
    }, 6000);
    return () => clearInterval(t);
  }, [autoPlay, isOpen]);

  // Keyboard navigation
  useEffect(() => {
    if (!isOpen) return;
    const handler = (e: KeyboardEvent) => {
      if (e.key === 'ArrowRight' || e.key === 'ArrowDown') next();
      if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') prev();
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [isOpen, next, prev, onClose]);

  // Reset to first slide when opened
  useEffect(() => {
    if (isOpen) setSlideIdx(0);
  }, [isOpen]);

  if (!isOpen) return null;

  const slide = slides[slideIdx];
  const Icon = slide.icon;
  const progress = ((slideIdx + 1) / slides.length) * 100;

  return (
    <div
      className="fixed inset-0 z-50 bg-slate-950/90 backdrop-blur-lg flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-label="Presentation Demo"
    >
      <div
        className={`relative bg-slate-900 border ${slide.borderColor} rounded-2xl w-full max-w-4xl shadow-2xl overflow-hidden transition-opacity duration-200 ${
          animating ? 'opacity-0' : 'opacity-100'
        }`}
        style={{ minHeight: '520px' }}
      >
        {/* Top progress bar */}
        <div className="h-1 w-full bg-slate-800">
          <div
            className="h-full bg-gradient-to-r from-cyan-500 to-indigo-500 transition-all duration-500"
            style={{ width: `${progress}%` }}
          />
        </div>

        {/* Close button */}
        <button
          onClick={onClose}
          className="absolute top-4 right-4 z-10 p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
          aria-label="Close presentation"
        >
          <X className="w-5 h-5" />
        </button>

        <div className="p-8 flex flex-col h-full" style={{ minHeight: '519px' }}>
          {/* Slide header */}
          <div className="flex items-start space-x-4 mb-6">
            <div
              className={`w-12 h-12 rounded-xl ${slide.bgColor} border ${slide.borderColor} flex items-center justify-center flex-shrink-0`}
            >
              <Icon className={`w-6 h-6 ${slide.accentColor}`} />
            </div>
            <div className="flex-1 min-w-0">
              <span
                className={`inline-block text-[10px] font-mono font-bold px-2 py-0.5 rounded border ${slide.tagColor} mb-1`}
              >
                {slide.tag} — SLIDE {slideIdx + 1}/{slides.length}
              </span>
              <h2 className={`text-3xl font-extrabold ${slide.accentColor} leading-tight`}>
                {slide.title}
              </h2>
              <p className="text-slate-400 text-sm mt-0.5 font-sans">{slide.subtitle}</p>
            </div>
          </div>

          {/* Bullets */}
          <ul className="flex-1 space-y-3 mb-6">
            {slide.bullets.map((bullet, i) => (
              <li key={i} className="flex items-start space-x-3">
                <span className={`mt-1.5 w-1.5 h-1.5 rounded-full flex-shrink-0 ${slide.accentColor.replace('text-', 'bg-')}`} />
                <span className="text-slate-200 text-sm leading-relaxed font-sans">{bullet}</span>
              </li>
            ))}
          </ul>

          {/* Stats row */}
          {(slide.stat || slide.stat2) && (
            <div className="flex gap-4 mb-6">
              {slide.stat && (
                <div className={`flex-1 rounded-xl ${slide.bgColor} border ${slide.borderColor} p-4 text-center`}>
                  <div className={`text-3xl font-extrabold font-mono ${slide.accentColor}`}>
                    {slide.stat.value}
                  </div>
                  <div className="text-xs text-slate-400 mt-1 font-mono">{slide.stat.label}</div>
                </div>
              )}
              {slide.stat2 && (
                <div className={`flex-1 rounded-xl ${slide.bgColor} border ${slide.borderColor} p-4 text-center`}>
                  <div className={`text-3xl font-extrabold font-mono ${slide.accentColor}`}>
                    {slide.stat2.value}
                  </div>
                  <div className="text-xs text-slate-400 mt-1 font-mono">{slide.stat2.label}</div>
                </div>
              )}
            </div>
          )}

          {/* Navigation controls */}
          <div className="flex items-center justify-between border-t border-slate-800 pt-4">
            {/* Auto-play toggle */}
            <button
              onClick={() => setAutoPlay((v) => !v)}
              className="inline-flex items-center space-x-2 px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-white font-mono text-xs border border-slate-700 transition-colors"
            >
              {autoPlay ? (
                <Pause className="w-4 h-4 text-amber-400" />
              ) : (
                <Play className="w-4 h-4 text-cyan-400 fill-cyan-400" />
              )}
              <span>{autoPlay ? 'Pause (6s)' : 'Auto-Play (6s)'}</span>
            </button>

            {/* Dot indicators */}
            <div className="flex items-center space-x-1.5">
              {slides.map((_, i) => (
                <button
                  key={i}
                  onClick={() => goTo(i)}
                  className={`rounded-full transition-all duration-200 ${
                    i === slideIdx
                      ? `w-5 h-2 ${slide.accentColor.replace('text-', 'bg-')}`
                      : 'w-2 h-2 bg-slate-700 hover:bg-slate-500'
                  }`}
                  aria-label={`Go to slide ${i + 1}`}
                />
              ))}
            </div>

            {/* Prev / Next */}
            <div className="flex space-x-2">
              <button
                disabled={slideIdx === 0}
                onClick={prev}
                className="inline-flex items-center space-x-1 px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-slate-300 hover:text-white text-xs font-mono disabled:opacity-40 transition-colors"
              >
                <ChevronLeft className="w-4 h-4" />
                <span>Prev</span>
              </button>
              {slideIdx < slides.length - 1 ? (
                <button
                  onClick={next}
                  className="inline-flex items-center space-x-1 px-4 py-2 rounded-xl bg-gradient-to-r from-cyan-500 to-indigo-600 hover:from-cyan-400 hover:to-indigo-500 text-slate-950 font-bold text-xs shadow-md shadow-cyan-500/20 transition-all font-mono"
                >
                  <span>Next</span>
                  <ChevronRight className="w-4 h-4" />
                </button>
              ) : (
                <button
                  onClick={onClose}
                  className="inline-flex items-center space-x-1 px-4 py-2 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-600 hover:from-emerald-400 hover:to-teal-500 text-slate-950 font-bold text-xs shadow-md shadow-emerald-500/20 transition-all font-mono"
                >
                  <span>Finish</span>
                  <ShieldCheck className="w-4 h-4" />
                </button>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default PresentationDemoView;
