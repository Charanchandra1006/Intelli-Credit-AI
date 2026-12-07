"use client";

import { useEffect, useState, useRef } from "react";
import {
  FileSearch,
  Brain,
  CheckCircle2,
  AlertCircle,
  Loader2,
  FileText,
  TrendingUp,
  Globe,
  Network,
  ShieldCheck,
  Lightbulb,
  FileSignature,
  ClipboardCheck,
} from "lucide-react";

import { API_BASE } from "@/lib/api";

const STEP_ICONS = [
  FileSearch, // 1 - Page detection
  Brain, // 2 - Gemini extraction
  CheckCircle2, // 3 - Validation
  TrendingUp, // 4 - Ratios
  FileText, // 5 - RAG context
  ClipboardCheck, // 6 - FinBERT sentiment
  Globe, // 7 - Web research
  Network, // 8 - Corporate graph
  ShieldCheck, // 9 - Credit risk
  AlertCircle, // 10 - Fraud
  Lightbulb, // 11 - SHAP
  FileSignature, // 12 - CAM
];

interface ProgressState {
  request_id: string;
  company: string;
  status: "running" | "complete" | "failed";
  current_step: number;
  total_steps: number;
  step_label: string;
  progress_pct: number;
  error?: string;
}

interface Props {
  requestId: string;
  onComplete: () => void;
}

export function AnalysisProgress({ requestId, onComplete }: Props) {
  const [state, setState] = useState<ProgressState | null>(null);
  const [elapsedSecs, setElapsedSecs] = useState(0);
  const pollRef = useRef<NodeJS.Timeout | null>(null);
  const timerRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    if (!requestId) return;

    // Elapsed timer
    timerRef.current = setInterval(() => setElapsedSecs((s) => s + 1), 1000);

    // Poll /progress every 1.5 seconds
    const poll = async () => {
      try {
        const res = await fetch(`${API_BASE}/progress/${requestId}`);
        if (!res.ok) return;
        const data: ProgressState = await res.json();
        setState(data);

        if (data.status === "complete" || data.status === "failed") {
          clearInterval(pollRef.current!);
          clearInterval(timerRef.current!);
          if (data.status === "complete") {
            setTimeout(onComplete, 600);
          }
        }
      } catch {
        // Server may not have registered the ID yet — keep polling
      }
    };

    pollRef.current = setInterval(poll, 1500);
    poll(); // immediate first call

    return () => {
      clearInterval(pollRef.current!);
      clearInterval(timerRef.current!);
    };
  }, [requestId]);

  const fmtTime = (s: number) =>
    `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;

  if (!state) {
    return (
      <div className="flex items-center justify-center gap-3 py-12 text-slate-500">
        <Loader2 className="w-5 h-5 animate-spin" />
        <span className="text-sm">Initialising pipeline...</span>
      </div>
    );
  }

  const isFailed = state.status === "failed";
  const isComplete = state.status === "complete";

  return (
    <div className="bg-white border rounded-xl shadow-sm overflow-hidden">
      {/* Header */}
      <div
        className={`px-6 py-4 flex items-center justify-between
        ${isFailed ? "bg-red-900" : isComplete ? "bg-emerald-800" : "bg-slate-900"} text-white`}
      >
        <div className="flex items-center gap-2">
          {isFailed ? (
            <AlertCircle className="w-4 h-4 text-red-300" />
          ) : isComplete ? (
            <CheckCircle2 className="w-4 h-4 text-emerald-300" />
          ) : (
            <Loader2 className="w-4 h-4 animate-spin text-indigo-300" />
          )}
          <span className="text-sm font-semibold">
            {isFailed
              ? "Analysis Failed"
              : isComplete
                ? "Analysis Complete"
                : "Analysing Document..."}
          </span>
        </div>
        <span className="text-xs text-white/60 font-mono">
          {fmtTime(elapsedSecs)}
        </span>
      </div>

      <div className="p-6 space-y-5">
        {/* Progress bar */}
        <div>
          <div className="flex justify-between text-xs text-slate-500 mb-1.5">
            <span>{state.step_label}</span>
            <span className="font-medium">{state.progress_pct}%</span>
          </div>
          <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
            <div
              className={`h-full rounded-full transition-all duration-700
                ${isFailed ? "bg-red-500" : isComplete ? "bg-emerald-500" : "bg-indigo-500"}`}
              style={{ width: `${state.progress_pct}%` }}
            />
          </div>
        </div>

        {/* Step dots */}
        <div className="grid grid-cols-6 sm:grid-cols-12 gap-1">
          {Array.from({ length: state.total_steps }, (_, i) => {
            const stepNum = i + 1;
            const done = stepNum < state.current_step || isComplete;
            const active = stepNum === state.current_step && !isComplete;
            const Icon = STEP_ICONS[i] || Loader2;

            return (
              <div key={stepNum} className="flex flex-col items-center gap-1">
                <div
                  className={`w-7 h-7 rounded-full flex items-center justify-center transition-all duration-300
                  ${
                    done
                      ? "bg-indigo-600 text-white"
                      : active
                        ? "bg-indigo-100 text-indigo-600 ring-2 ring-indigo-400 ring-offset-1"
                        : "bg-slate-100 text-slate-300"
                  }`}
                >
                  {active ? (
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  ) : (
                    <Icon className="w-3.5 h-3.5" />
                  )}
                </div>
                <span
                  className={`text-[9px] font-medium leading-tight text-center
                  ${done ? "text-indigo-600" : active ? "text-indigo-500" : "text-slate-300"}`}
                >
                  {stepNum}
                </span>
              </div>
            );
          })}
        </div>

        {/* Error message */}
        {isFailed && state.error && (
          <div className="bg-red-50 border border-red-200 rounded-lg px-4 py-3">
            <p className="text-sm text-red-700 font-medium">Error</p>
            <p className="text-xs text-red-600 mt-0.5">{state.error}</p>
          </div>
        )}

        {/* Tip */}
        {!isFailed && !isComplete && (
          <p className="text-xs text-slate-400 text-center">
            Step {state.current_step} of {state.total_steps} —
            {state.current_step <= 4
              ? " PDF analysis takes 60–90 seconds for large reports."
              : state.current_step <= 8
                ? " Web research and sentiment analysis in progress."
                : " Generating risk scores and credit appraisal memo..."}
          </p>
        )}
      </div>
    </div>
  );
}
