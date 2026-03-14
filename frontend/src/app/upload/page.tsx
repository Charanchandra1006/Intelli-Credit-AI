"use client";

import { CAFUploadForm } from "@/components/CAFUploadForm";

export default function UploadPage() {
  return (
    <div className="flex flex-col items-center justify-center min-h-[calc(100vh-80px)] p-6 bg-slate-50">
      <div className="max-w-2xl w-full">
        <div className="text-center mb-8">
          <div className="inline-flex items-center gap-2 bg-indigo-50 text-indigo-600 text-xs font-semibold px-3 py-1.5 rounded-full mb-3">
            <span className="w-1.5 h-1.5 bg-indigo-500 rounded-full animate-pulse" />
            Intelli-Credit AI Engine v3.0
          </div>
          <h1 className="text-3xl font-black tracking-tight text-slate-900 mb-2">
            Corporate Credit Analysis
          </h1>
          <p className="text-slate-500 text-sm max-w-md mx-auto">
            Upload an annual report and fill in the Credit Application Form. The
            AI engine will reconcile data, compute loan affordability, and
            generate a bank-grade Credit Appraisal Memo.
          </p>
        </div>

        {/* Step guide */}
        <div className="grid grid-cols-4 gap-3 mb-8">
          {[
            { n: "1", t: "Upload PDF", d: "Annual Report" },
            { n: "2", t: "Fill CAF", d: "Loan Details" },
            { n: "3", t: "AI Analysis", d: "~60-90 secs" },
            { n: "4", t: "View Report", d: "Full Dashboard" },
          ].map((s) => (
            <div
              key={s.n}
              className="bg-white border rounded-xl p-3 text-center shadow-sm"
            >
              <div className="w-6 h-6 bg-indigo-600 text-white rounded-full text-xs font-bold flex items-center justify-center mx-auto mb-1.5">
                {s.n}
              </div>
              <p className="text-xs font-semibold text-slate-700">{s.t}</p>
              <p className="text-[10px] text-slate-400">{s.d}</p>
            </div>
          ))}
        </div>

        <CAFUploadForm />
      </div>
    </div>
  );
}
