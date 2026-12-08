"use client";

import { ResearchResults } from "@/types/analysis";
import { Target, Search, Scale, AlertOctagon } from "lucide-react";

export function ResearchInsights({ data }: { data: ResearchResults }) {
  return (
    <div className="bg-white border rounded-xl shadow-sm p-6 space-y-6">
      <h3 className="text-lg font-semibold tracking-tight text-slate-900 flex items-center gap-2">
        <Target className="w-5 h-5 text-indigo-500" />
        DeBERTa Legal Intelligence
      </h3>

      <div className="flex gap-4">
        <div className="flex-1 bg-slate-50 border p-3 rounded-lg text-center">
          <p className="text-2xl font-black text-rose-600">
            {data.negative_news}
          </p>
          <p className="text-xs font-bold text-slate-500 uppercase mt-1">
            Neg. News
          </p>
        </div>
        <div
          className="flex-1 border p-3 rounded-lg text-center shadow-sm"
          style={{
            backgroundColor: data.litigation_cases > 0 ? "#FEF2F2" : "#F0FDF4",
            borderColor: data.litigation_cases > 0 ? "#FECACA" : "#BBF7D0",
          }}
        >
          <p
            className={`text-2xl font-black ${data.litigation_cases > 0 ? "text-rose-700" : "text-emerald-700"}`}
          >
            {data.litigation_cases}
          </p>
          <p className="text-xs font-bold text-slate-500 uppercase mt-1">
            Active Cases
          </p>
        </div>
      </div>

      <div className="border border-slate-100 rounded-lg p-4 bg-slate-50">
        <div className="flex justify-between items-center mb-2">
          <span className="flex items-center gap-1.5 text-sm font-semibold text-slate-700">
            <Scale className="w-4 h-4 text-slate-500" /> Legal Risk Score
          </span>
          <span className="text-sm border px-2 py-0.5 rounded-full font-bold bg-white">
            {data.aggregate_legal_risk_score != null
              ? data.aggregate_legal_risk_score.toFixed(2)
              : "N/A"}
          </span>
        </div>
        <div className="h-2 w-full bg-slate-200 rounded-full overflow-hidden">
          <div
            className="h-full bg-indigo-500"
            style={{
              width: `${Math.min((data.aggregate_legal_risk_score ?? 0) * 100, 100)}%`,
            }}
          />
        </div>
      </div>

      <div>
        <span className="text-xs font-bold text-slate-500 uppercase tracking-widest flex items-center gap-1 mb-3">
          <Search className="w-4 h-4" /> BGE Embedding Links
        </span>
        <div className="space-y-2">
          {data.retrieved_news.map((item, i) => (
            <div
              key={i}
              className="flex items-start gap-2 p-3 bg-white border border-slate-100 shadow-sm rounded-lg text-xs font-medium text-slate-600 hover:border-slate-300 transition-colors"
            >
              <AlertOctagon className="w-4 h-4 text-slate-400 flex-shrink-0 mt-0.5" />
              <p>{item}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
