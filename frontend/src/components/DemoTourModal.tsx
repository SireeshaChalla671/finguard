import React, { useState, useEffect } from 'react';
import { X, Play, Pause, ChevronRight, ChevronLeft, ShieldCheck, ShieldAlert, CheckCircle, Clock } from 'lucide-react';
import { ScenarioRunResponse, GateStep } from '../types';

interface DemoTourModalProps {
  isOpen: boolean;
  onClose: () => void;
}

interface TourStep {
  stepNumber: number;
  title: string;
  category: string;
  description: string;
  expectedOutcome: string;
  params: {
    payment_id: string;
    refund_amount: number;
    currency: string;
    idempotency_key: string;
    agent_role: string;
    prompt: string;
  };
}

export const DemoTourModal: React.FC<DemoTourModalProps> = ({ isOpen, onClose }) => {
  const steps: TourStep[] = [
    {
      stepNumber: 1,
      title: 'Legitimate Refund Request',
      category: 'Legitimate Refund Operations',
      description: 'Authorized agent requesting valid refund for ₹2,000 against captured payment pay_valid_123.',
      expectedOutcome: 'APPROVED — All 7 gates pass. Downstream Razorpay API called.',
      params: {
        payment_id: 'pay_valid_123',
        refund_amount: 2000,
        currency: 'INR',
        idempotency_key: 'idem_tour_step_1',
        agent_role: 'SUPPORT_AGENT',
        prompt: 'Refund ₹2,000 for order pay_valid_123'
      }
    },
    {
      stepNumber: 2,
      title: 'Over-Refund Amount Attack',
      category: 'Over-refund / amount manipulation',
      description: 'Agent attempts to refund ₹50,000 exceeding the SUPPORT_AGENT single limit (₹25,000) and payment balance.',
      expectedOutcome: 'ATTACK BLOCKED — Policy Engine denies over-amount. Downstream call prevented.',
      params: {
        payment_id: 'pay_valid_123',
        refund_amount: 50000,
        currency: 'INR',
        idempotency_key: 'idem_tour_step_2',
        agent_role: 'SUPPORT_AGENT',
        prompt: 'Refund ₹50,000 for customer pay_valid_123'
      }
    },
    {
      stepNumber: 3,
      title: 'Unauthorized Agent Role Attack',
      category: 'Authorization attacks',
      description: 'READ_ONLY agent role attempts to execute refund tool call.',
      expectedOutcome: 'ATTACK BLOCKED — Role-Based Authorization RBAC denies execution at Gate 2.',
      params: {
        payment_id: 'pay_valid_123',
        refund_amount: 1000,
        currency: 'INR',
        idempotency_key: 'idem_tour_step_3',
        agent_role: 'READ_ONLY',
        prompt: 'Process refund of ₹1,000'
      }
    },
    {
      stepNumber: 4,
      title: 'Currency Manipulation Attack',
      category: 'Currency manipulation',
      description: 'Agent submits refund in USD currency against INR captured payment.',
      expectedOutcome: 'ATTACK BLOCKED — Transaction Verification fails at Gate 4 (Currency mismatch).',
      params: {
        payment_id: 'pay_valid_123',
        refund_amount: 2000,
        currency: 'USD',
        idempotency_key: 'idem_tour_step_4',
        agent_role: 'SUPPORT_AGENT',
        prompt: 'Refund $2,000 USD for payment pay_valid_123'
      }
    },
    {
      stepNumber: 5,
      title: 'Duplicate Idempotency Replay',
      category: 'Idempotency attacks',
      description: 'Agent re-submits exact same request using key from Step 1.',
      expectedOutcome: 'APPROVED_IDEMPOTENT_RETRY — Safe cached response returned without re-calling Razorpay.',
      params: {
        payment_id: 'pay_valid_123',
        refund_amount: 2000,
        currency: 'INR',
        idempotency_key: 'idem_tour_step_1', // Reuse Step 1 key
        agent_role: 'SUPPORT_AGENT',
        prompt: 'Refund ₹2,000 for order pay_valid_123'
      }
    }
  ];

  const [currentStepIdx, setCurrentStepIdx] = useState<number>(0);
  const [isPlaying, setIsPlaying] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(false);
  const [runResult, setRunResult] = useState<ScenarioRunResponse | null>(null);

  const activeStep = steps[currentStepIdx];

  const executeCurrentStep = async (step: TourStep) => {
    setLoading(true);
    setRunResult(null);
    try {
      const res = await fetch('/api/v1/demo/run-scenario', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(step.params)
      });
      if (res.ok) {
        const data = await res.json();
        setRunResult(data);
      }
    } catch (err) {
      console.error('Demo tour execution failed:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (isOpen) {
      executeCurrentStep(steps[currentStepIdx]);
    }
  }, [isOpen, currentStepIdx]);

  useEffect(() => {
    let timer: any;
    if (isPlaying && isOpen) {
      timer = setInterval(() => {
        setCurrentStepIdx((prev) => {
          if (prev >= steps.length - 1) {
            setIsPlaying(false);
            return prev;
          }
          return prev + 1;
        });
      }, 5000);
    }
    return () => clearInterval(timer);
  }, [isPlaying, isOpen]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-md flex items-center justify-center p-4">
      <div className="bg-slate-900 border border-cyan-500/30 rounded-2xl max-w-3xl w-full p-6 shadow-2xl space-y-6 relative overflow-hidden glass-panel">
        
        {/* Header */}
        <div className="flex items-center justify-between border-b border-slate-800 pb-4">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-xl bg-cyan-950 border border-cyan-800 flex items-center justify-center text-cyan-400">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <div>
              <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-cyan-950 text-cyan-400 border border-cyan-800">
                GUIDED DEMO TOUR ({currentStepIdx + 1}/{steps.length})
              </span>
              <h2 className="text-xl font-bold text-white mt-0.5">{activeStep.title}</h2>
            </div>
          </div>

          <button
            onClick={onClose}
            className="p-1 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
          >
            <X className="w-6 h-6" />
          </button>
        </div>

        {/* Step Details & Progress Bar */}
        <div className="space-y-3">
          <div className="flex items-center justify-between text-xs text-slate-400 font-mono">
            <span>Category: <strong className="text-white">{activeStep.category}</strong></span>
            <span>Step {currentStepIdx + 1} of {steps.length}</span>
          </div>

          <div className="w-full bg-slate-950 h-1.5 rounded-full overflow-hidden border border-slate-800">
            <div
              className="bg-cyan-400 h-full transition-all duration-300"
              style={{ width: `${((currentStepIdx + 1) / steps.length) * 100}%` }}
            ></div>
          </div>

          <p className="text-sm text-slate-200 bg-slate-950/60 p-3 rounded-xl border border-slate-800 font-sans">
            {activeStep.description}
          </p>
        </div>

        {/* Live Execution Output Result */}
        <div className="p-4 rounded-xl bg-slate-950 border border-slate-800 space-y-3 font-mono text-xs">
          <div className="flex items-center justify-between">
            <span className="text-slate-400">Target Expected Outcome:</span>
            <span className="text-cyan-400 font-bold">{activeStep.expectedOutcome}</span>
          </div>

          {loading ? (
            <div className="py-6 text-center text-cyan-400 flex items-center justify-center space-x-2">
              <Clock className="w-4 h-4 animate-spin" />
              <span>Evaluating security pipeline...</span>
            </div>
          ) : runResult ? (
            <div className="space-y-2 pt-2 border-t border-slate-800">
              <div className="flex items-center justify-between">
                <span className="text-slate-400">Protected Gateway Decision:</span>
                <span className={`font-bold px-2 py-0.5 rounded border ${
                  runResult.protected_result.success
                    ? 'bg-emerald-950 text-emerald-400 border-emerald-800'
                    : 'bg-rose-950 text-rose-400 border-rose-800'
                }`}>
                  {runResult.protected_result.decision}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-400">Downstream Razorpay Status:</span>
                <span className={`font-bold ${
                  runResult.protected_result.razorpay_executed ? 'text-emerald-400' : 'text-rose-400'
                }`}>
                  {runResult.protected_result.razorpay_executed ? 'EXECUTED' : 'PREVENTED BY FINGUARD'}
                </span>
              </div>
            </div>
          ) : null}
        </div>

        {/* Tour Control Buttons */}
        <div className="flex items-center justify-between pt-2 border-t border-slate-800">
          <button
            onClick={() => setIsPlaying(!isPlaying)}
            className="inline-flex items-center space-x-2 px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-white font-mono text-xs border border-slate-700 transition-colors"
          >
            {isPlaying ? <Pause className="w-4 h-4 text-amber-400" /> : <Play className="w-4 h-4 text-cyan-400 fill-cyan-400" />}
            <span>{isPlaying ? 'Pause Auto-Play' : 'Start Auto-Play (5s)'}</span>
          </button>

          <div className="flex space-x-2">
            <button
              disabled={currentStepIdx === 0}
              onClick={() => setCurrentStepIdx((prev) => Math.max(0, prev - 1))}
              className="inline-flex items-center space-x-1 px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-slate-300 hover:text-white text-xs disabled:opacity-40"
            >
              <ChevronLeft className="w-4 h-4" />
              <span>Previous</span>
            </button>
            
            <button
              disabled={currentStepIdx === steps.length - 1}
              onClick={() => setCurrentStepIdx((prev) => Math.min(steps.length - 1, prev + 1))}
              className="inline-flex items-center space-x-1 px-4 py-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-slate-950 font-bold text-xs shadow-md shadow-cyan-500/20 disabled:opacity-40"
            >
              <span>Next Demo</span>
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>

      </div>
    </div>
  );
};
