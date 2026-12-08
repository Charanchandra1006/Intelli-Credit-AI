"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { fetchApplications } from "@/lib/api";
import { ApplicationSummary } from "@/types/analysis";
import { FileText, Clock, ArrowRight, RefreshCcw } from "lucide-react";

function decisionClasses(decision: string | null) {
  const norm = (decision || "").toUpperCase();
  if (norm === "APPROVE") return "bg-emerald-50 text-emerald-700 border-emerald-200";
  if (norm === "REJECT") return "bg-red-50 text-red-700 border-red-200";
  return "bg-amber-50 text-amber-700 border-amber-200";
}

export default function HistoryPage() {
  const { data, isLoading, isError, error, refetch } = useQuery<ApplicationSummary[]>({
    queryKey: ["applicationsHistory"],
    queryFn: () => fetchApplications(50),
  });

  return (
    <div className="min-h-screen bg-slate-50 p-6">
      <div className="max-w-6xl mx-auto">
        <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
          <div>
            <h1 className="text-2xl font-black tracking-tight text-slate-900">
              Underwriting Application History
            </h1>
            <p className="text-sm text-slate-500 mt-0.5">
              Persisted credit analyses, risk scores, and credit officer overrides stored in NeonDB.
            </p>
          </div>
          <div className="flex items-center gap-3">
            <button
              onClick={() => refetch()}
              className="px-3.5 py-2 border border-slate-200 rounded-lg text-xs font-semibold bg-white hover:bg-slate-50 text-slate-700 flex items-center gap-1.5"
            >
              <RefreshCcw className="w-3.5 h-3.5" /> Refresh
            </button>
            <Link
              href="/upload"
              className="px-4 py-2 rounded-lg text-xs font-semibold bg-indigo-600 hover:bg-indigo-700 text-white"
            >
              + New Analysis
            </Link>
          </div>
        </div>

        <div className="bg-white border border-slate-100 rounded-2xl shadow-sm overflow-hidden">
          {isLoading ? (
            <div className="p-10 text-center text-sm text-slate-500">
              Loading persisted credit applications...
            </div>
          ) : isError ? (
            <div className="p-10 text-center text-sm text-red-600">
              {(error as Error)?.message || "Could not load application history."}
            </div>
          ) : !data || data.length === 0 ? (
            <div className="p-12 text-center">
              <FileText className="w-10 h-10 text-slate-300 mx-auto mb-3" />
              <p className="text-sm font-semibold text-slate-700">
                No credit analyses recorded yet
              </p>
              <p className="text-xs text-slate-400 mt-1 mb-4">
                Run your first corporate underwriting analysis to inspect history and officer overrides here.
              </p>
              <Link
                href="/upload"
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-slate-900 text-white text-xs font-semibold"
              >
                Upload Annual Report <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-100 text-xs text-slate-500 font-semibold">
                    <th className="text-left px-5 py-3">Company</th>
                    <th className="text-left px-4 py-3">Mode</th>
                    <th className="text-right px-4 py-3">Score</th>
                    <th className="text-center px-4 py-3">Rating</th>
                    <th className="text-left px-4 py-3">Decision / Override</th>
                    <th className="text-left px-4 py-3">Date</th>
                    <th className="text-right px-5 py-3">Report</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.map((app) => (
                    <tr key={app.application_id} className="hover:bg-slate-50/60">
                      <td className="px-5 py-3.5 font-semibold text-slate-800">
                        {app.company_name}
                        <span className="block text-[11px] font-normal text-slate-400">
                          App #{app.application_id}
                        </span>
                      </td>
                      <td className="px-4 py-3.5 uppercase text-xs font-medium text-slate-500">
                        {app.mode}
                      </td>
                      <td className="px-4 py-3.5 text-right font-mono font-bold text-slate-700">
                        {app.score != null ? `${app.score}/100` : "—"}
                      </td>
                      <td className="px-4 py-3.5 text-center">
                        <span className="text-xs font-bold px-2.5 py-0.5 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-100">
                          {app.rating || "—"}
                        </span>
                      </td>
                      <td className="px-4 py-3.5">
                        <span
                          className={`inline-block text-xs font-semibold px-2.5 py-0.5 rounded-full border ${decisionClasses(app.decision)}`}
                        >
                          {(app.decision || "PENDING").replace("_", " ")}
                        </span>
                        {app.override_decision && (
                          <span className="block text-[11px] text-slate-500 mt-0.5">
                            Officer override by {app.reviewer || "Reviewer"}
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3.5 text-xs text-slate-500 whitespace-nowrap">
                        <span className="inline-flex items-center gap-1">
                          <Clock className="w-3 h-3 text-slate-400" />
                          {app.created_at
                            ? new Date(app.created_at).toLocaleString("en-IN", {
                                dateStyle: "medium",
                                timeStyle: "short",
                              })
                            : "—"}
                        </span>
                      </td>
                      <td className="px-5 py-3.5 text-right">
                        <Link
                          href={`/analysis?id=${app.application_id}`}
                          className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-800"
                        >
                          Open <ArrowRight className="w-3.5 h-3.5" />
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
