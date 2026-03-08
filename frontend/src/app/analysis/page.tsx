"use client";

import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { CreditAnalysisResult } from "@/types/analysis";
import { RiskGauge } from "@/components/RiskGauge";
import { FinancialCharts } from "@/components/FinancialCharts";
import { ResearchInsights } from "@/components/ResearchInsights";
import { CAMViewer } from "@/components/CAMViewer";
import { LoadingState } from "@/components/LoadingState";
import { ShieldAlert } from "lucide-react";
import { queryClient } from "@/lib/queryClient";

export default function AnalysisDashboard() {
  const router = useRouter();
  const [company, setCompany] = useState("");

  useEffect(() => {
    if (typeof window !== "undefined") {
      const stored = localStorage.getItem("current_analysis_company");
      if (stored) setCompany(stored);
      else router.push("/upload");
    }
  }, [router]);

  const { data, isLoading, isError } = useQuery<CreditAnalysisResult>({
    queryKey: ["creditAnalysis", company],
    enabled: !!company,
    staleTime: 1000 * 60 * 60, // 1 hour
  });

  if (isLoading || !data) {
    return <LoadingState />;
  }

  if (isError) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[calc(100vh-80px)] p-6 bg-slate-50">
        <ShieldAlert className="w-12 h-12 text-red-500 mb-4" />
        <h2 className="text-xl font-semibold text-slate-800">
          Analysis Failed
        </h2>
        <p className="text-slate-500 mt-2">
          The backend could not process the company. Please ensure the API is
          online.
        </p>
        <button
          onClick={() => router.push("/upload")}
          className="mt-8 px-6 py-2 bg-slate-900 border text-white rounded-lg text-sm font-semibold hover:bg-slate-800"
        >
          Return to Upload
        </button>
      </div>
    );
  }

  return (
    <div className="p-6 md:p-10 max-w-7xl mx-auto space-y-8">
      {/* Header Section */}
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h2 className="text-3xl font-bold tracking-tight text-slate-900">
            {company}
          </h2>
          <p className="text-slate-500 font-medium">
            Credit Risk Dashboard & Analysis Results
          </p>
        </div>
        <button
          onClick={() => router.push("/upload")}
          className="px-4 py-2 border rounded-md text-sm font-semibold bg-white shadow-sm hover:bg-slate-50 text-slate-700"
        >
          New Analysis
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Left Col: Risk Gauge & Overview */}
        <div className="col-span-1 space-y-6">
          <RiskGauge
            score={data.risk_score}
            defaultProb={data.default_probability}
            fraudRisk={data.fraud_risk}
            topFactors={data.top_risk_factors}
            creditRating={data.credit_rating}
          />
          <ResearchInsights data={data.research_results} />
        </div>

        {/* Right Col: Financials & GenAI Report */}
        <div className="col-span-1 md:col-span-2 space-y-6">
          <FinancialCharts
            financialData={data.financial_data}
            sentiment={data.financial_sentiment}
          />
          <CAMViewer report={data.cam_report} />
        </div>
      </div>
    </div>
  );
}
