import {
  Loader2,
  Database,
  BrainCircuit,
  FileSearch,
  ShieldCheck,
} from "lucide-react";

export function LoadingState() {
  return (
    <div className="flex flex-col items-center justify-center min-h-[calc(100vh-80px)] p-6 bg-slate-50">
      <div className="max-w-md w-full bg-white border border-slate-200 shadow-sm rounded-2xl p-8 text-center">
        <div className="relative w-20 h-20 mx-auto mb-6">
          <div className="absolute inset-0 border-4 border-slate-100 rounded-full"></div>
          <div className="absolute inset-0 border-4 border-indigo-500 rounded-full border-t-transparent animate-spin"></div>
          <div className="absolute inset-0 flex items-center justify-center">
            <BrainCircuit className="w-8 h-8 text-indigo-500" />
          </div>
        </div>

        <h3 className="text-xl font-bold text-slate-900 mb-2">
          Analyzing company financials...
        </h3>
        <p className="text-sm text-slate-500 mb-8">
          The AI engine is synthesizing millions of data points.
        </p>

        <div className="space-y-4 text-left">
          <div className="flex items-center gap-3 text-sm">
            <Loader2 className="w-4 h-4 text-blue-500 animate-spin" />
            <span className="text-slate-700 font-medium">
              Parsing PDF documents & extracting tabular data
            </span>
          </div>
          <div className="flex items-center gap-3 text-sm">
            <Loader2 className="w-4 h-4 text-emerald-500 animate-spin" />
            <span className="text-slate-700 font-medium">
              Running GenAI DeBERTa on legal risk signals
            </span>
          </div>
          <div className="flex items-center gap-3 text-sm">
            <Loader2 className="w-4 h-4 text-orange-500 animate-spin" />
            <span className="text-slate-700 font-medium">
              Computing rule-based credit risk score
            </span>
          </div>
          <div className="flex items-center gap-3 text-sm opacity-50">
            <Loader2 className="w-4 h-4 text-slate-400 rotate-90" />
            <span className="text-slate-600 font-medium">
              Generating Credit Appraisal Memo (CAM)
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
