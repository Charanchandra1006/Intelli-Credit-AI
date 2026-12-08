"use client";

import { useQuery } from "@tanstack/react-query";
import { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { CreditAnalysisResult } from "@/types/analysis";
import { FullDashboard } from "@/components/FullDashboard";
import { LoadingState } from "@/components/LoadingState";
import { ShieldAlert, RefreshCcw, ArrowLeft } from "lucide-react";
import {
  clearAnalysisResult,
  fetchApplicationDetail,
  loadAnalysisResult,
} from "@/lib/api";

function AnalysisDashboardInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const idParam = searchParams.get("id");
  const appId = idParam ? Number(idParam) : null;

  const [company, setCompany] = useState("");
  const [hydrated, setHydrated] = useState(false);

  useEffect(() => {
    if (appId) {
      setHydrated(true);
      return;
    }
    if (typeof window !== "undefined") {
      const stored = localStorage.getItem("current_analysis_company");
      if (stored) {
        const cached = loadAnalysisResult(stored);
        if (cached) {
          setCompany(stored);
        } else {
          router.push("/upload");
        }
      } else {
        router.push("/upload");
      }
      setHydrated(true);
    }
  }, [appId, router]);

  const { data, isLoading, isError, refetch } = useQuery<CreditAnalysisResult>({
    queryKey: appId ? ["creditApplication", appId] : ["creditAnalysis", company],
    queryFn: async () => {
      if (appId) {
        const detail = await fetchApplicationDetail(appId);
        const base = (detail.result || {}) as CreditAnalysisResult;
        return {
          ...base,
          application_id: detail.application_id,
          company_profile: base.company_profile || detail.company,
          human_review: detail.decision
            ? {
                reviewer: detail.decision.reviewer,
                override_decision: detail.decision.override_decision,
                override_reason: detail.decision.override_reason,
                reviewed_at: detail.decision.reviewed_at,
              }
            : undefined,
        };
      }
      const cached = loadAnalysisResult(company);
      if (!cached) {
        throw new Error("Analysis result expired. Please re-run analysis.");
      }
      return cached;
    },
    enabled: hydrated && (Boolean(appId) || Boolean(company)),
    initialData: () => (!appId && company ? loadAnalysisResult(company) : undefined),
    staleTime: 1000 * 60 * 5,
  });

  if (!hydrated || isLoading || !data) {
    if (isError) {
      return (
        <div className="flex flex-col items-center justify-center min-h-[calc(100vh-80px)] p-6 bg-slate-50">
          <ShieldAlert className="w-12 h-12 text-red-400 mb-4" />
          <h2 className="text-xl font-semibold text-slate-800">
            Report Unavailable
          </h2>
          <p className="text-slate-500 mt-2 text-sm text-center max-w-sm">
            The requested analysis could not be loaded from session storage or database.
          </p>
          <button
            onClick={() => router.push("/upload")}
            className="mt-6 px-6 py-2.5 bg-slate-900 text-white rounded-lg text-sm font-semibold
              hover:bg-slate-800 flex items-center gap-2"
          >
            <ArrowLeft className="w-4 h-4" /> New Analysis
          </button>
        </div>
      );
    }
    return <LoadingState />;
  }

  const displayCompany = data.company_profile?.company_name || company || "Borrower Report";
  const effectiveDecision =
    data.human_review?.override_decision ||
    data.decision?.credit_decision ||
    data.final_credit_decision ||
    "";

  const now = new Date().toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });

  return (
    <div className="min-h-screen bg-slate-50">
      <div className="bg-white border-b border-slate-100 sticky top-0 z-10 shadow-sm">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between gap-4">
          <div>
            <h1 className="text-xl font-black tracking-tight text-slate-900">
              {displayCompany}
            </h1>
            <p className="text-xs text-slate-400 mt-0.5">
              Credit Analysis Report · {now}
              {effectiveDecision && (() => {
                const decLabel = effectiveDecision.replace("_", " ");
                return (
                  <span
                    className={`ml-2 font-semibold
                    ${
                      decLabel === "APPROVE"
                        ? "text-emerald-600"
                        : decLabel === "REJECT"
                          ? "text-red-600"
                          : "text-amber-600"
                    }`}
                  >
                    · {decLabel}
                    {data.human_review?.override_decision ? " (Officer Override)" : ""}
                  </span>
                );
              })()}
            </p>
          </div>
          <button
            onClick={() => {
              if (company) clearAnalysisResult(company);
              router.push("/upload");
            }}
            className="px-4 py-2 border border-slate-200 rounded-lg text-sm font-semibold
              bg-white shadow-sm hover:bg-slate-50 text-slate-700 flex items-center gap-1.5"
          >
            <RefreshCcw className="w-3.5 h-3.5" /> New Analysis
          </button>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-6 py-8">
        <FullDashboard data={data} onDecisionOverridden={() => refetch()} />
      </div>
    </div>
  );
}

export default function AnalysisDashboard() {
  return (
    <Suspense fallback={<LoadingState />}>
      <AnalysisDashboardInner />
    </Suspense>
  );
}
