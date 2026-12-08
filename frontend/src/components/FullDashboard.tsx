"use client";

import { useState } from "react";
import { CreditAnalysisResult, ReconciliationItem } from "@/types/analysis";
import { submitDecisionOverride } from "@/lib/api";
import { CAMViewer } from "@/components/CAMViewer";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend,
} from "recharts";
import {
  ShieldCheck,
  TrendingUp,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  Info,
  Building2,
  Users,
  Layers,
  IndianRupee,
  FileText,
  Scale,
  Activity,
  Clock,
  Percent,
  BadgeCheck,
  AlertOctagon,
} from "lucide-react";

// ── Helpers ─────────────────────────────────────────────────────────────
const fmtNum = (n: number | undefined | null) => {
  if (n === undefined || n === null || isNaN(n)) return "—";
  const abs = Math.abs(n);
  if (abs >= 1e12) return `₹${(n / 1e12).toFixed(2)}T`;
  if (abs >= 1e9) return `₹${(n / 1e9).toFixed(2)}B`;
  if (abs >= 1e7) return `₹${(n / 1e7).toFixed(2)} Cr`;
  if (abs >= 1e5) return `₹${(n / 1e5).toFixed(2)} L`;
  return `₹${n.toLocaleString()}`;
};

const fmtPct = (n: number | undefined | null) =>
  n !== undefined && n !== null && !isNaN(n) ? `${(n * 100).toFixed(2)}%` : "—";

const fmtRatio = (n: number | undefined | null) =>
  n !== undefined && n !== null && !isNaN(n) ? n.toFixed(2) : "—";

function StatusBadge({
  status,
  size = "sm",
}: {
  status: string;
  size?: "sm" | "lg";
}) {
  const map: Record<string, string> = {
    OK: "bg-emerald-50 text-emerald-700 border-emerald-200",
    SAFE: "bg-emerald-50 text-emerald-700 border-emerald-200",
    APPROVE: "bg-emerald-600 text-white border-emerald-600",
    WARNING: "bg-amber-50 text-amber-700 border-amber-200",
    MODERATE: "bg-amber-50 text-amber-700 border-amber-200",
    "CONDITIONAL APPROVAL": "bg-amber-500 text-white border-amber-500",
    FLAG: "bg-red-50 text-red-700 border-red-200",
    "HIGH RISK": "bg-red-50 text-red-700 border-red-200",
    UNSECURED: "bg-amber-50 text-amber-700 border-amber-200",
    RISKY: "bg-red-50 text-red-700 border-red-200",
    REJECT: "bg-red-600 text-white border-red-600",
    HIGH: "bg-red-100 text-red-700 border-red-200",
    MEDIUM: "bg-amber-100 text-amber-700 border-amber-200",
    LOW: "bg-emerald-100 text-emerald-700 border-emerald-200",
  };
  const cls =
    map[status?.toUpperCase()] ??
    "bg-slate-100 text-slate-600 border-slate-200";
  return (
    <span
      className={`inline-flex items-center border rounded-full font-semibold tracking-wide
      ${size === "lg" ? "text-sm px-4 py-1.5" : "text-xs px-2.5 py-0.5"} ${cls}`}
    >
      {status}
    </span>
  );
}

function SectionCard({
  title,
  icon,
  children,
  className = "",
}: {
  title: string;
  icon: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={`bg-white rounded-2xl border border-slate-100 shadow-sm overflow-hidden ${className}`}
    >
      <div className="flex items-center gap-2.5 px-6 py-4 border-b border-slate-100 bg-slate-50/60">
        <span className="text-indigo-500">{icon}</span>
        <h2 className="text-sm font-bold text-slate-700 tracking-wide uppercase">
          {title}
        </h2>
      </div>
      <div className="p-6">{children}</div>
    </div>
  );
}

function MetricCard({
  label,
  value,
  sub,
  color = "indigo",
}: {
  label: string;
  value: string;
  sub?: string;
  color?: string;
}) {
  const colors: Record<string, string> = {
    indigo: "text-indigo-600",
    emerald: "text-emerald-600",
    amber: "text-amber-600",
    red: "text-red-600",
    slate: "text-slate-600",
  };
  return (
    <div className="bg-slate-50 border border-slate-100 rounded-xl p-4">
      <p className="text-xs text-slate-500 font-medium mb-1">{label}</p>
      <p className={`text-2xl font-bold ${colors[color] ?? colors.indigo}`}>
        {value}
      </p>
      {sub && <p className="text-xs text-slate-400 mt-0.5">{sub}</p>}
    </div>
  );
}

// ── Main Dashboard ───────────────────────────────────────────────────────
export function FullDashboard({
  data,
  onDecisionOverridden,
}: {
  data: CreditAnalysisResult;
  onDecisionOverridden?: () => void;
}) {
  const [reviewer, setReviewer] = useState(data.human_review?.reviewer || "");
  const [overrideChoice, setOverrideChoice] = useState(
    data.human_review?.override_decision || "CONDITIONAL APPROVAL",
  );
  const [overrideReason, setOverrideReason] = useState(
    data.human_review?.override_reason || "",
  );
  const [reviewMsg, setReviewMsg] = useState<string | null>(null);
  const [reviewSaving, setReviewSaving] = useState(false);
  const [localReview, setLocalReview] = useState(data.human_review);

  const handleOverrideSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!data.application_id || !reviewer.trim() || !overrideReason.trim()) return;
    setReviewSaving(true);
    setReviewMsg(null);
    try {
      const updated = await submitDecisionOverride(data.application_id, {
        reviewer: reviewer.trim(),
        override_decision: overrideChoice,
        override_reason: overrideReason.trim(),
      });
      setLocalReview({
        reviewer: updated.reviewer,
        override_decision: updated.override_decision,
        override_reason: updated.override_reason,
        reviewed_at: updated.reviewed_at,
      });
      setReviewMsg(`Saved officer decision: ${updated.override_decision}`);
      onDecisionOverridden?.();
    } catch (err: any) {
      setReviewMsg(err?.message || "Failed to save officer decision.");
    } finally {
      setReviewSaving(false);
    }
  };
  const fd = data.financial_data ?? {};
  const ratios = data.financial_ratios ?? {};
  const sent = data.financial_sentiment ?? {
    positive: 0,
    neutral: 0,
    negative: 0,
  };
  const research = data.research_results ?? {};
  const recon = data.reconciliation;
  const afford = data.affordability;
  const dec = data.decision;
  const profile = data.company_profile;
  const segs = data.segments ?? [];
  const mgmt = data.management ?? [];

  // Risk score color
  const riskColor =
    data.risk_score < 30 ? "emerald" : data.risk_score < 60 ? "amber" : "red";

  // Bar chart data
  const barData = [
    { name: "Revenue", value: (fd.revenue ?? 0) / 1e7 },
    { name: "Net Profit", value: (fd.net_profit ?? 0) / 1e7 },
    { name: "EBITDA", value: (fd.ebitda ?? 0) / 1e7 },
    { name: "Total Debt", value: (fd.total_debt ?? 0) / 1e7 },
    { name: "Equity", value: (fd.equity ?? fd.net_worth ?? 0) / 1e7 },
  ].filter((d) => d.value !== 0);

  const BAR_COLORS = ["#6366f1", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6"];

  // Sentiment pie
  const pieData = [
    { name: "Positive", value: sent.positive ?? 0 },
    { name: "Neutral", value: sent.neutral ?? 0 },
    { name: "Negative", value: sent.negative ?? 0 },
  ].filter((d) => d.value > 0);
  const PIE_COLORS = ["#10b981", "#94a3b8", "#ef4444"];

  return (
    <div className="space-y-6">
      {/* ── S1: Credit Risk Overview ─────────────────────────────────────────── */}
      <SectionCard
        title="Credit Risk Overview"
        icon={<ShieldCheck className="w-4 h-4" />}
      >
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          <MetricCard
            label="Risk Score"
            value={`${data.risk_score ?? "—"} / 100`}
            sub="Lower is better"
            color={riskColor}
          />
          <MetricCard
            label="Credit Rating"
            value={data.credit_rating ?? "—"}
            color="indigo"
          />
          <MetricCard
            label="Default Probability"
            value={
              data.default_probability != null
                ? `${(data.default_probability * 100).toFixed(1)}%`
                : "—"
            }
            color={riskColor}
          />
          <MetricCard
            label="Fraud Risk"
            value={data.fraud_risk ?? "—"}
            color={
              data.fraud_risk?.toUpperCase() === "HIGH"
                ? "red"
                : data.fraud_risk?.toUpperCase() === "MEDIUM"
                  ? "amber"
                  : "emerald"
            }
          />
        </div>

        {/* Risk score bar */}
        <div className="mt-5">
          <div className="flex justify-between text-xs text-slate-400 mb-1.5">
            <span>Safe (0)</span>
            <span>Moderate (50)</span>
            <span>High Risk (100)</span>
          </div>
          <div className="relative h-3 bg-gradient-to-r from-emerald-200 via-amber-200 to-red-200 rounded-full">
            <div
              className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2 w-4 h-4 bg-white border-2 border-indigo-500 rounded-full shadow"
              style={{ left: `${data.risk_score ?? 0}%` }}
            />
          </div>
          <p className="text-center text-xs text-slate-500 mt-2">
            Risk Score: {data.risk_score}/100 — {data.loan_recommendation}
          </p>
        </div>
      </SectionCard>

      {/* ── S2: Financial Health ──────────────────────────────────────────────── */}
      <SectionCard
        title="Financial Health"
        icon={<TrendingUp className="w-4 h-4" />}
      >
        <div className="grid grid-cols-3 sm:grid-cols-6 gap-3 mb-6">
          {[
            { label: "Revenue", v: fmtNum(fd.revenue) },
            { label: "Net Profit", v: fmtNum(fd.net_profit) },
            { label: "EBITDA", v: fmtNum(fd.ebitda) },
            { label: "Total Debt", v: fmtNum(fd.total_debt) },
            { label: "Equity", v: fmtNum(fd.equity ?? fd.net_worth) },
            { label: "Oper. Cash Flow", v: fmtNum(fd.operating_cash_flow) },
          ].map((item) => (
            <div
              key={item.label}
              className="bg-slate-50 border border-slate-100 rounded-xl p-3 text-center"
            >
              <p className="text-[10px] text-slate-400 font-medium mb-0.5">
                {item.label}
              </p>
              <p className="text-sm font-bold text-slate-800">{item.v}</p>
            </div>
          ))}
        </div>

        {/* Financial ratios */}
        <div className="grid grid-cols-3 sm:grid-cols-5 gap-3 mb-6">
          {[
            { label: "D/E Ratio", v: fmtRatio(ratios.debt_to_equity) },
            { label: "Profit Margin", v: fmtPct(ratios.profit_margin) },
            { label: "ROE", v: fmtPct(ratios.roe) },
            {
              label: "Interest Coverage",
              v: fmtRatio(ratios.interest_coverage),
            },
            {
              label: "Revenue Growth",
              v:
                ratios.revenue_growth != null
                  ? fmtPct(ratios.revenue_growth)
                  : "N/A",
            },
          ].map((item) => (
            <div
              key={item.label}
              className="bg-indigo-50 border border-indigo-100 rounded-xl p-3 text-center"
            >
              <p className="text-[10px] text-indigo-400 font-medium mb-0.5">
                {item.label}
              </p>
              <p className="text-sm font-bold text-indigo-700">{item.v}</p>
            </div>
          ))}
        </div>

        {barData.length > 0 && (
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={barData} barSize={36}>
              <XAxis
                dataKey="name"
                tick={{ fontSize: 11, fill: "#94a3b8" }}
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                tick={{ fontSize: 10, fill: "#94a3b8" }}
                axisLine={false}
                tickLine={false}
                tickFormatter={(v) => `₹${v}Cr`}
              />
              <Tooltip
                formatter={(v: number) => [`₹${v.toFixed(2)} Cr`, ""]}
                contentStyle={{
                  borderRadius: 8,
                  fontSize: 12,
                  border: "1px solid #e2e8f0",
                }}
              />
              <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                {barData.map((_, i) => (
                  <Cell key={i} fill={BAR_COLORS[i % BAR_COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        )}
      </SectionCard>

      {/* ── S3: Data Integrity / Reconciliation ──────────────────────────────── */}
      {recon && (
        <SectionCard
          title="Data Integrity Check — Reconciliation"
          icon={<Scale className="w-4 h-4" />}
        >
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b text-xs text-slate-400 font-semibold">
                  <th className="text-left pb-3 pr-4">Field</th>
                  <th className="text-right pb-3 pr-4">CAF Declared</th>
                  <th className="text-right pb-3 pr-4">PDF Extracted</th>
                  <th className="text-right pb-3 pr-4">Variance</th>
                  <th className="text-right pb-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-50">
                {recon.items.map((item: ReconciliationItem, i: number) => (
                  <tr
                    key={i}
                    className="hover:bg-slate-50/50 transition-colors"
                  >
                    <td className="py-3 pr-4 font-medium text-slate-700">
                      {item.field}
                    </td>
                    <td className="py-3 pr-4 text-right text-slate-600">
                      {fmtNum(item.caf_value)}
                    </td>
                    <td className="py-3 pr-4 text-right text-slate-600">
                      {fmtNum(item.pdf_value)}
                    </td>
                    <td
                      className={`py-3 pr-4 text-right font-medium
                      ${
                        item.status === "FLAG"
                          ? "text-red-600"
                          : item.status === "WARNING"
                            ? "text-amber-600"
                            : "text-emerald-600"
                      }`}
                    >
                      {item.difference_pct}
                    </td>
                    <td className="py-3 text-right">
                      <StatusBadge status={item.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="mt-4 flex items-center gap-3">
            <span className="text-sm font-semibold text-slate-600">
              Fraud Risk Level:
            </span>
            <StatusBadge status={recon.fraud_level} />
          </div>

          {recon.fraud_flags.length > 0 && (
            <div className="mt-3 bg-red-50 border border-red-100 rounded-xl p-4 space-y-1.5">
              {recon.fraud_flags.map((f, i) => (
                <div
                  key={i}
                  className="flex items-start gap-2 text-sm text-red-700"
                >
                  <AlertTriangle className="w-4 h-4 mt-0.5 flex-shrink-0 text-red-400" />
                  <span>{f}</span>
                </div>
              ))}
            </div>
          )}
        </SectionCard>
      )}

      {/* ── Multi-Source Financial Triangulation ───────────────────────────── */}
      {data.triangulation?.available && (
        <SectionCard
          title="Multi-Source Financial Triangulation"
          icon={<Scale className="w-4 h-4" />}
        >
          <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-semibold text-slate-500">Sources Compared:</span>
              {(data.triangulation.sources_compared || []).map((s, idx) => (
                <span
                  key={idx}
                  className="text-[11px] bg-indigo-50 text-indigo-700 border border-indigo-100 rounded-full px-2.5 py-0.5 font-medium"
                >
                  {s}
                </span>
              ))}
            </div>
            <div className="flex items-center gap-3">
              <span className="text-xs font-bold text-slate-700">
                Integrity Score: {data.triangulation.triangulation_score ?? "—"}/100
              </span>
              <StatusBadge status={data.triangulation.overall_integrity || "VERIFIED"} />
            </div>
          </div>

          {data.triangulation.checks && data.triangulation.checks.length > 0 && (
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b text-slate-400 font-semibold">
                    <th className="text-left pb-2 pr-3">Verification Check</th>
                    <th className="text-left pb-2 pr-3">Comparison</th>
                    <th className="text-right pb-2 pr-3">Variance</th>
                    <th className="text-right pb-2">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-50">
                  {data.triangulation.checks.map((chk, idx) => (
                    <tr key={idx} className="hover:bg-slate-50/60">
                      <td className="py-2.5 pr-3">
                        <p className="font-semibold text-slate-700">{chk.check}</p>
                        <p className="text-[11px] text-slate-400">{chk.note}</p>
                      </td>
                      <td className="py-2.5 pr-3 text-slate-600">
                        {chk.source_a}: {typeof chk.value_a === "number" ? fmtNum(chk.value_a) : chk.value_a} vs{" "}
                        {chk.source_b}: {typeof chk.value_b === "number" ? fmtNum(chk.value_b) : chk.value_b}
                      </td>
                      <td className="py-2.5 pr-3 text-right font-mono text-slate-600">
                        {chk.variance_pct != null ? `${chk.variance_pct.toFixed(1)}%` : "—"}
                      </td>
                      <td className="py-2.5 text-right">
                        <StatusBadge status={chk.status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </SectionCard>
      )}

      {/* ── S4: Loan Affordability ─────────────────────────────────────────────  */}
      {afford && data.caf_data && (
        <SectionCard
          title="Loan Affordability Analysis"
          icon={<IndianRupee className="w-4 h-4" />}
        >
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-5">
            <MetricCard
              label="Loan Amount"
              value={fmtNum(data.caf_data.requested_loan_amount)}
            />
            <MetricCard
              label="Monthly EMI"
              value={fmtNum(afford.emi)}
              sub={`${data.caf_data.tenure_months}mo tenure`}
            />
            <MetricCard
              label="Annual Rate"
              value={`${data.caf_data.interest_rate_percent ?? "—"}%`}
            />
            <MetricCard
              label="Collateral"
              value={fmtNum(data.caf_data.collateral_value)}
            />
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <div className="rounded-xl border p-4 text-center">
              <p className="text-xs text-slate-400 font-medium mb-1">DSCR</p>
              <p className="text-2xl font-bold text-slate-800">
                {afford.dscr?.toFixed(2)}
              </p>
              <StatusBadge status={afford.dscr_status} />
              <p className="text-[10px] text-slate-400 mt-1.5">
                {afford.dscr_status === "SAFE"
                  ? ">1.5 — strong serviceability"
                  : afford.dscr_status === "MODERATE"
                    ? "1.2-1.5 — adequate"
                    : afford.dscr_status === "RISKY"
                      ? "1.0-1.2 — tight"
                      : "<1.0 — cannot service"}
              </p>
            </div>
            <div className="rounded-xl border p-4 text-center">
              <p className="text-xs text-slate-400 font-medium mb-1">
                Loan-to-Value
              </p>
              <p className="text-2xl font-bold text-slate-800">
                {afford.ltv_status === "UNSECURED"
                  ? "N/A"
                  : `${((afford.ltv ?? 0) * 100).toFixed(1)}%`}
              </p>
              <StatusBadge status={afford.ltv_status} />
              <p className="text-[10px] text-slate-400 mt-1.5">
                {afford.ltv_status === "UNSECURED"
                  ? "No collateral provided"
                  : afford.ltv_status === "SAFE"
                    ? "<60% — well secured"
                    : afford.ltv_status === "MODERATE"
                      ? "60-80% — adequate cover"
                      : ">80% — undercollateralised"}
              </p>
            </div>
            <div className="rounded-xl border p-4 text-center">
              <p className="text-xs text-slate-400 font-medium mb-1">
                Post-Loan D/EBITDA
              </p>
              <p className="text-2xl font-bold text-slate-800">
                {afford.debt_to_ebitda?.toFixed(1)}x
              </p>
              <StatusBadge
                status={
                  afford.debt_to_ebitda > 6
                    ? "HIGH RISK"
                    : afford.debt_to_ebitda > 4
                      ? "MODERATE"
                      : "SAFE"
                }
              />
            </div>
            <div className="rounded-xl border p-4 text-center">
              <p className="text-xs text-slate-400 font-medium mb-1">
                Annual Debt Service
              </p>
              <p className="text-2xl font-bold text-slate-800">
                {fmtNum(afford.annual_debt_service)}
              </p>
              <p className="text-[10px] text-slate-400 mt-1.5">EMI × 12</p>
            </div>
          </div>
        </SectionCard>
      )}

      {/* ── S5: Credit Decision ───────────────────────────────────────────────── */}
      {dec && (
        <SectionCard
          title="Credit Decision Panel"
          icon={<BadgeCheck className="w-4 h-4" />}
        >
          <div className="flex flex-col items-center py-4 gap-5">
            <div
              className={`rounded-2xl px-10 py-5 text-center border-2
              ${
                dec.credit_decision === "APPROVE"
                  ? "bg-emerald-50 border-emerald-200"
                  : dec.credit_decision === "REJECT"
                    ? "bg-red-50 border-red-200"
                    : "bg-amber-50 border-amber-200"
              }`}
            >
              {dec.credit_decision === "APPROVE" ? (
                <CheckCircle2 className="w-12 h-12 text-emerald-500 mx-auto mb-2" />
              ) : dec.credit_decision === "REJECT" ? (
                <XCircle className="w-12 h-12 text-red-500 mx-auto mb-2" />
              ) : (
                <AlertOctagon className="w-12 h-12 text-amber-500 mx-auto mb-2" />
              )}
              <p className="text-3xl font-black tracking-tight">
                {dec.credit_decision === "APPROVE"
                  ? "APPROVED"
                  : dec.credit_decision === "REJECT"
                    ? "REJECTED"
                    : "CONDITIONAL APPROVAL"}
              </p>
            </div>
            <p className="text-sm text-slate-500 text-center max-w-lg">
              {dec.decision_rationale}
            </p>

            <div className="grid grid-cols-3 gap-4 w-full max-w-lg">
              <div className="text-center">
                <p className="text-xs text-slate-400 mb-1">Data Integrity</p>
                <StatusBadge status={recon?.fraud_level ?? "LOW"} />
              </div>
              <div className="text-center">
                <p className="text-xs text-slate-400 mb-1">Affordability</p>
                <StatusBadge status={dec.dscr_status} />
              </div>
              <div className="text-center">
                <p className="text-xs text-slate-400 mb-1">Collateral</p>
                <StatusBadge status={dec.ltv_status} />
              </div>
            </div>
          </div>
        </SectionCard>
      )}

      {/* ── Human-in-the-Loop Credit Officer Review & Override ──────────────── */}
      {data.application_id && (
        <SectionCard
          title="Credit Officer Review & Decision Override"
          icon={<BadgeCheck className="w-4 h-4" />}
        >
          {localReview?.override_decision && (
            <div className="mb-4 bg-indigo-50 border border-indigo-200 rounded-xl p-4 text-xs text-indigo-900">
              <p className="font-bold">
                Recorded Officer Decision: {localReview.override_decision}
              </p>
              <p className="mt-1">
                Reviewer: {localReview.reviewer} · Rationale: {localReview.override_reason}
              </p>
            </div>
          )}
          <form onSubmit={handleOverrideSubmit} className="grid grid-cols-1 sm:grid-cols-3 gap-3 items-end">
            <div>
              <label className="block text-[11px] font-semibold text-slate-500 mb-1">
                Credit Officer Name
              </label>
              <input
                type="text"
                required
                value={reviewer}
                onChange={(e) => setReviewer(e.target.value)}
                placeholder="e.g. A. Sharma"
                className="w-full rounded-lg border border-slate-200 px-3 py-2 text-xs text-slate-800"
              />
            </div>
            <div>
              <label className="block text-[11px] font-semibold text-slate-500 mb-1">
                Final Officer Decision
              </label>
              <select
                value={overrideChoice}
                onChange={(e) => setOverrideChoice(e.target.value)}
                className="w-full rounded-lg border border-slate-200 px-3 py-2 text-xs text-slate-800 bg-white"
              >
                <option value="APPROVE">APPROVE</option>
                <option value="CONDITIONAL APPROVAL">CONDITIONAL APPROVAL</option>
                <option value="REJECT">REJECT</option>
              </select>
            </div>
            <div>
              <label className="block text-[11px] font-semibold text-slate-500 mb-1">
                Override Rationale
              </label>
              <input
                type="text"
                required
                value={overrideReason}
                onChange={(e) => setOverrideReason(e.target.value)}
                placeholder="Reason for approval / condition / rejection"
                className="w-full rounded-lg border border-slate-200 px-3 py-2 text-xs text-slate-800"
              />
            </div>
            <div className="sm:col-span-3 flex items-center justify-between gap-3 pt-1">
              <span className="text-xs text-slate-500">
                {reviewMsg || "AI output is advisory; credit officer sign-off is persisted to NeonDB."}
              </span>
              <button
                type="submit"
                disabled={reviewSaving}
                className="px-4 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold disabled:opacity-50"
              >
                {reviewSaving ? "Saving..." : "Record Officer Decision"}
              </button>
            </div>
          </form>
        </SectionCard>
      )}

      {/* ── S6: Legal & Sentiment Intelligence ───────────────────────────────── */}
      <SectionCard
        title="Legal & Sentiment Intelligence"
        icon={<Activity className="w-4 h-4" />}
      >
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <MetricCard
                label="Litigation Cases"
                value={
                  research.research_available === false
                    ? "Unavailable"
                    : String(research.litigation_cases ?? 0)
                }
                color={
                  research.research_available === false
                    ? "slate"
                    : research.litigation_cases > 0
                      ? "red"
                      : "emerald"
                }
              />
              <MetricCard
                label="Negative News"
                value={
                  research.research_available === false
                    ? "Unavailable"
                    : String(research.negative_news ?? 0)
                }
                color={
                  research.research_available === false
                    ? "slate"
                    : research.negative_news > 3
                      ? "red"
                      : "slate"
                }
              />
            </div>
            <MetricCard
              label="Sector Outlook"
              value={
                research.research_available === false
                  ? "UNAVAILABLE"
                  : (research.sector_outlook ?? "Unknown")
                      .toString()
                      .toUpperCase()
              }
              color={
                research.research_available === false
                  ? "slate"
                  : research.sector_outlook === "high"
                    ? "red"
                    : research.sector_outlook === "moderate"
                      ? "amber"
                      : "emerald"
              }
            />
            {research.director_screening && (research.director_screening.screened_count ?? 0) > 0 && (
              <div
                className={`border rounded-xl p-3 text-xs ${
                  (research.director_screening.flagged_directors?.length ?? 0) > 0
                    ? "bg-red-50 border-red-200 text-red-800"
                    : "bg-emerald-50 border-emerald-200 text-emerald-800"
                }`}
              >
                <p className="font-bold">
                  Director Screening ({research.director_screening.screened_count} key directors checked)
                </p>
                {(research.director_screening.flagged_directors?.length ?? 0) > 0 ? (
                  <p className="mt-0.5">
                    Adverse/legal hits matched for:{" "}
                    {research.director_screening.flagged_directors!.join(", ")}
                  </p>
                ) : (
                  <p className="mt-0.5">
                    No disambiguated tribunal, SEBI, or adverse legal hits found for screened directors.
                  </p>
                )}
              </div>
            )}
            {research.news_articles && research.news_articles.length > 0 && (
              <div className="bg-slate-50 border border-slate-100 rounded-xl p-4 space-y-2">
                <p className="text-xs font-bold text-slate-600 mb-1">
                  Web Intelligence & Tribunal Sources
                </p>
                {research.news_articles.slice(0, 5).map((art, idx) => (
                  <div key={idx} className="text-xs border-b border-slate-100 pb-2 last:border-0 last:pb-0">
                    <div className="flex items-center justify-between gap-2">
                      {art.url ? (
                        <a
                          href={art.url}
                          target="_blank"
                          rel="noreferrer"
                          className="font-semibold text-indigo-600 hover:underline block truncate"
                        >
                          {art.title || art.url}
                        </a>
                      ) : (
                        <p className="font-semibold text-slate-700">{art.title || "Source"}</p>
                      )}
                      {(art.forum || art.category) && (
                        <span className="shrink-0 text-[10px] font-semibold px-1.5 py-0.5 rounded bg-slate-200 text-slate-700">
                          {art.forum || art.category}
                        </span>
                      )}
                    </div>
                    {art.published_date && (
                      <span className="text-[10px] text-slate-400">{art.published_date}</span>
                    )}
                    <p className="text-slate-500 line-clamp-2 mt-0.5">{art.snippet}</p>
                  </div>
                ))}
              </div>
            )}
            {data.top_risk_factors?.length > 0 && (
              <div className="bg-amber-50 border border-amber-100 rounded-xl p-4 space-y-1.5">
                <p className="text-xs font-bold text-amber-700 mb-2">
                  Key Risk Factors
                </p>
                {data.top_risk_factors.map((f, i) => (
                  <div
                    key={i}
                    className="flex items-start gap-2 text-xs text-amber-800"
                  >
                    <Info className="w-3 h-3 mt-0.5 flex-shrink-0" />
                    <span>{f}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
          {pieData.length > 0 && (
            <div>
              <p className="text-xs text-slate-400 font-medium mb-3 text-center">
                Sentiment Breakdown
              </p>
              <ResponsiveContainer width="100%" height={180}>
                <PieChart>
                  <Pie
                    data={pieData}
                    cx="50%"
                    cy="50%"
                    innerRadius={45}
                    outerRadius={70}
                    dataKey="value"
                  >
                    {pieData.map((_, i) => (
                      <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={{ borderRadius: 8, fontSize: 12 }} />
                  <Legend iconSize={10} wrapperStyle={{ fontSize: 11 }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </SectionCard>

      {/* ── Enterprise AI & Stress Analytics ───────────────────────────────── */}
      {(data.stress_testing?.available ||
        data.shareholding_pattern?.available ||
        data.gst_analysis?.available ||
        data.bank_statement_analysis?.available ||
        data.circular_trading?.available ||
        data.due_diligence_insights?.available ||
        (data.early_warning_signals && data.early_warning_signals.length > 0) ||
        data.monitoring_alert?.message) && (
        <SectionCard
          title="Stress Testing & Risk Monitoring"
          icon={<ShieldCheck className="w-4 h-4" />}
        >
          {/* Only render external/unbacked module metrics when genuinely provided/available */}
          {(data.gst_analysis?.available ||
            data.circular_trading?.available ||
            data.shareholding_pattern?.available ||
            data.bank_statement_analysis?.available) && (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-5">
              {data.gst_analysis?.available && (
                <MetricCard
                  label="GST Variance"
                  value={`${data.gst_analysis.variance_pct}%`}
                  color={data.gst_analysis.variance_pct > 10 ? "red" : "emerald"}
                />
              )}
              {data.circular_trading?.available && (
                <MetricCard
                  label="Circular Trading Risk"
                  value={data.circular_trading.circular_trading_risk}
                  color={data.circular_trading.circular_trading_risk === "HIGH" ? "red" : "emerald"}
                />
              )}
              {data.shareholding_pattern?.available && (
                <MetricCard
                  label={
                    data.shareholding_pattern.pledged_shares_pct != null
                      ? "Pledged Shares"
                      : "Promoter Holding"
                  }
                  value={
                    data.shareholding_pattern.pledged_shares_pct != null
                      ? `${data.shareholding_pattern.pledged_shares_pct}%`
                      : `${data.shareholding_pattern.promoter_ownership_pct ?? "—"}%`
                  }
                  color={
                    (data.shareholding_pattern.pledged_shares_pct ?? 0) > 40
                      ? "red"
                      : "indigo"
                  }
                />
              )}
              {data.bank_statement_analysis?.available && (
                <MetricCard
                  label="Cash Flow Risk Score"
                  value={String(data.bank_statement_analysis.cash_flow_risk_score)}
                  color={data.bank_statement_analysis.cash_flow_risk_score > 60 ? "red" : "amber"}
                />
              )}
              {data.bank_statement_analysis?.available &&
                data.bank_statement_analysis?.repayment_discipline && (
                <MetricCard
                  label="Repayment Discipline"
                  value={String(data.bank_statement_analysis.repayment_discipline)}
                  color={
                    data.bank_statement_analysis.repayment_discipline === "STRESSED"
                      ? "red"
                      : data.bank_statement_analysis.repayment_discipline === "IRREGULAR"
                        ? "amber"
                        : "emerald"
                  }
                />
              )}
            </div>
          )}

          {data.circular_trading?.available && data.circular_trading?.path && (
            <div className="mb-4 bg-red-50 border border-red-100 rounded-xl p-3 text-xs text-red-700">
              <p className="font-bold">Circular Trading Loop Detected</p>
              <p className="mt-0.5 font-mono">
                {data.circular_trading.path}
                {data.circular_trading.cycle_volume ? ` (Volume: ${fmtNum(data.circular_trading.cycle_volume)})` : ""}
              </p>
            </div>
          )}

          {/* Stress Testing Scenarios */}
          {data.stress_testing?.available && (
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-5">
              {[
                {
                  label: "Revenue / EBITDA -20%",
                  item: data.stress_testing.scenario_revenue_drop_20pct,
                },
                {
                  label: "Interest Rate +200 bps",
                  item: data.stress_testing.scenario_interest_rate_up_200bps,
                },
                {
                  label: "Sector Downturn (-25% / +150 bps)",
                  item: data.stress_testing.scenario_sector_downturn,
                },
              ].map(
                ({ label, item }) =>
                  item && (
                    <div
                      key={label}
                      className="bg-slate-50 border border-slate-100 rounded-xl p-4 flex items-center justify-between"
                    >
                      <div>
                        <p className="text-xs text-slate-500 font-medium">{label}</p>
                        <p className="text-lg font-bold text-slate-800 mt-0.5">
                          DSCR {item.dscr?.toFixed(2)}x
                        </p>
                      </div>
                      <StatusBadge status={item.risk} />
                    </div>
                  ),
              )}
            </div>
          )}

          {data.due_diligence_insights?.available && (
            <div className="mb-5 bg-indigo-50 border border-indigo-100 rounded-xl p-4 flex items-start justify-between gap-4">
              <div>
                <p className="text-xs font-bold text-indigo-700 mb-1">
                  Officer Due Diligence Notes
                </p>
                <p className="text-xs text-slate-700">
                  {data.due_diligence_insights.reason}
                </p>
              </div>
              <StatusBadge
                status={
                  data.due_diligence_insights.insight_risk_adjustment > 0
                    ? `+${data.due_diligence_insights.insight_risk_adjustment} RISK`
                    : data.due_diligence_insights.insight_risk_adjustment < 0
                      ? `${data.due_diligence_insights.insight_risk_adjustment} RISK`
                      : "NEUTRAL"
                }
              />
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {data.early_warning_signals && data.early_warning_signals.length > 0 && (
              <div className="bg-red-50 border border-red-100 rounded-xl p-4">
                <p className="text-xs font-bold text-red-700 mb-2 flex items-center gap-1">
                  <AlertOctagon className="w-4 h-4" /> Early Warning Signals
                </p>
                <div className="space-y-1.5 flex flex-col">
                  {data.early_warning_signals.map((sig, i) => (
                    <span key={i} className="text-xs text-red-600 flex items-start gap-1">
                      <span className="w-1.5 h-1.5 rounded-full bg-red-400 mt-1 shrink-0" /> {sig}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {data.monitoring_alert?.message && (
              <div
                className={`border rounded-xl p-4 ${
                  data.monitoring_alert.status === "ALERT"
                    ? "bg-red-50 border-red-100"
                    : data.monitoring_alert.status === "WATCH"
                      ? "bg-amber-50 border-amber-100"
                      : "bg-emerald-50 border-emerald-100"
                }`}
              >
                <p
                  className={`text-xs font-bold mb-1.5 flex items-center gap-1 ${
                    data.monitoring_alert.status === "ALERT"
                      ? "text-red-700"
                      : data.monitoring_alert.status === "WATCH"
                        ? "text-amber-700"
                        : "text-emerald-700"
                  }`}
                >
                  <Activity className="w-4 h-4" />
                  {data.monitoring_alert.alert || "Monitoring Status: Normal"}
                </p>
                <p className="text-xs text-slate-700">
                  {data.monitoring_alert.message}
                </p>
              </div>
            )}
          </div>
        </SectionCard>
      )}

      {/* ── Company Profile, Identifiers & Management ──────────────────────── */}
      {(profile || segs.length > 0 || mgmt.length > 0 || data.entity_resolution) && (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
          {profile && (
            <SectionCard
              title="Company Profile & Identifiers"
              icon={<Building2 className="w-4 h-4" />}
            >
              <div className="space-y-2.5 text-sm">
                {[
                  ["Legal Name", data.entity_resolution?.legal_name || profile.company_name],
                  ["CIN", data.entity_resolution?.cin || profile.cin || "—"],
                  ["PAN", data.entity_resolution?.pan || profile.pan || "—"],
                  ["GSTIN", data.entity_resolution?.gstin || profile.gstin || "—"],
                  ["Industry", profile.industry],
                  ["Registered Office", profile.headquarters],
                  ["Year Established", profile.year_of_incorporation ?? "—"],
                ].map(([k, v]) => (
                  <div
                    key={k}
                    className="flex justify-between gap-4 border-b border-slate-50 pb-2"
                  >
                    <span className="text-slate-400 font-medium">{k}</span>
                    <span className="text-slate-700 font-semibold text-right break-all">{v}</span>
                  </div>
                ))}
              </div>
              {segs.length > 0 && (
                <div className="mt-4">
                  <p className="text-xs font-bold text-slate-500 mb-2 flex items-center gap-1">
                    <Layers className="w-3.5 h-3.5" />
                    Business Segments
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {segs.map((s, i) => (
                      <span
                        key={i}
                        className="text-xs bg-indigo-50 text-indigo-600 border border-indigo-100 rounded-full px-3 py-0.5 font-medium"
                      >
                        {s}
                      </span>
                    ))}
                  </div>
                </div>
              )}
              {data.entity_resolution?.auditors && data.entity_resolution.auditors.length > 0 && (
                <div className="mt-4 pt-3 border-t border-slate-100">
                  <p className="text-xs font-bold text-slate-500 mb-1.5">Statutory Auditors</p>
                  {data.entity_resolution.auditors.map((a, idx) => (
                    <p key={idx} className="text-xs text-slate-700">
                      {a.name}{a.firm_reg_no ? ` (FRN: ${a.firm_reg_no})` : ""}
                    </p>
                  ))}
                </div>
              )}
              {data.entity_resolution?.subsidiaries && data.entity_resolution.subsidiaries.length > 0 && (
                <div className="mt-4 pt-3 border-t border-slate-100">
                  <p className="text-xs font-bold text-slate-500 mb-1.5">
                    Subsidiaries & Associates ({data.entity_resolution.subsidiaries.length})
                  </p>
                  <div className="space-y-1">
                    {data.entity_resolution.subsidiaries.slice(0, 6).map((sub, idx) => (
                      <p key={idx} className="text-xs text-slate-700">
                        {sub.name}{sub.cin ? ` (${sub.cin})` : ""}
                      </p>
                    ))}
                  </div>
                </div>
              )}
            </SectionCard>
          )}

          {mgmt.length > 0 && (
            <SectionCard
              title="Directors & Key Management"
              icon={<Users className="w-4 h-4" />}
            >
              <div className="space-y-2">
                {mgmt.slice(0, 10).map((m, i) => {
                  const isFlagged = research.director_screening?.flagged_directors?.includes(m.name);
                  const isClean = research.director_screening?.clean_directors?.includes(m.name);
                  return (
                    <div
                      key={i}
                      className="flex items-center justify-between gap-3 py-1.5 border-b border-slate-50"
                    >
                      <div className="flex items-center gap-3">
                        <div className="w-7 h-7 bg-indigo-100 text-indigo-600 rounded-full flex items-center justify-center text-xs font-bold">
                          {m.name?.[0] ?? "?"}
                        </div>
                        <div>
                          <p className="text-xs font-semibold text-slate-800">
                            {m.name}
                          </p>
                          <p className="text-[10px] text-slate-400">
                            {m.designation}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center gap-1.5">
                        {isFlagged && (
                          <span className="text-[10px] font-semibold bg-red-100 text-red-700 px-2 py-0.5 rounded">
                            Flagged
                          </span>
                        )}
                        {!isFlagged && isClean && (
                          <span className="text-[10px] font-semibold bg-emerald-100 text-emerald-700 px-2 py-0.5 rounded">
                            Screened Clean
                          </span>
                        )}
                        {m.din && (
                          <span className="text-[10px] font-mono bg-slate-100 text-slate-600 px-2 py-0.5 rounded">
                            DIN {m.din}
                          </span>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </SectionCard>
          )}
        </div>
      )}

      {/* ── MCA Registry & Statutory Governance Disclosures ────────────────── */}
      {data.mca_filings?.available && (
        <SectionCard
          title="MCA Registry & Statutory Governance Disclosures"
          icon={<ShieldCheck className="w-4 h-4" />}
        >
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-4">
            <MetricCard
              label="Auditor Opinion"
              value={data.mca_filings.auditor_opinion || "N/A"}
              color={
                data.mca_filings.auditor_opinion?.includes("Qualified") ||
                data.mca_filings.auditor_opinion?.includes("Adverse")
                  ? "red"
                  : "emerald"
              }
            />
            <MetricCard
              label="Going Concern"
              value={data.mca_filings.going_concern_uncertainty ? "UNCERTAINTY" : "CLEAR"}
              color={data.mca_filings.going_concern_uncertainty ? "red" : "emerald"}
            />
            <MetricCard
              label="CARO Loan Default"
              value={data.mca_filings.caro_default_reported ? "REPORTED" : "NONE"}
              color={data.mca_filings.caro_default_reported ? "red" : "emerald"}
            />
            <MetricCard
              label="Charges Disclosed"
              value={data.mca_filings.registered_charges_disclosed ? "YES" : "NO"}
              color="indigo"
            />
          </div>
          {data.mca_filings.cin_decoded && (
            <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 bg-slate-50 border border-slate-100 rounded-xl p-3 text-xs mb-4">
              <div>
                <p className="text-[10px] text-slate-400">Listing</p>
                <p className="font-semibold text-slate-700">{data.mca_filings.cin_decoded.listing_status}</p>
              </div>
              <div>
                <p className="text-[10px] text-slate-400">Category</p>
                <p className="font-semibold text-slate-700">{data.mca_filings.cin_decoded.company_category}</p>
              </div>
              <div>
                <p className="text-[10px] text-slate-400">RoC State</p>
                <p className="font-semibold text-slate-700">{data.mca_filings.cin_decoded.roc_state}</p>
              </div>
              <div>
                <p className="text-[10px] text-slate-400">NIC Code</p>
                <p className="font-semibold text-slate-700">{data.mca_filings.cin_decoded.nic_code}</p>
              </div>
              <div>
                <p className="text-[10px] text-slate-400">Contingent Mentions</p>
                <p className="font-semibold text-slate-700">{data.mca_filings.contingent_liabilities_mentioned ?? 0} page(s)</p>
              </div>
            </div>
          )}
          {data.mca_filings.governance_flags && data.mca_filings.governance_flags.length > 0 && (
            <div className="bg-red-50 border border-red-100 rounded-xl p-3 mb-3 space-y-1">
              {data.mca_filings.governance_flags.map((f, idx) => (
                <p key={idx} className="text-xs text-red-700 font-medium">
                  • {f}
                </p>
              ))}
            </div>
          )}
          {data.mca_filings.public_registry_sources && data.mca_filings.public_registry_sources.length > 0 && (
            <div className="space-y-1.5">
              <p className="text-xs font-bold text-slate-500">Public Registry Cross-References</p>
              {data.mca_filings.public_registry_sources.map((src, idx) => (
                <div key={idx} className="text-xs bg-slate-50 rounded-lg p-2 border border-slate-100">
                  <a href={src.url} target="_blank" rel="noreferrer" className="font-semibold text-indigo-600 hover:underline">
                    [{src.registry}] {src.title || src.url}
                  </a>
                  <p className="text-slate-500 line-clamp-2 mt-0.5">{src.snippet}</p>
                </div>
              ))}
            </div>
          )}
        </SectionCard>
      )}

      {/* ── S7: Credit Appraisal Memorandum ──────────────────────────────────── */}
      {data.cam_report && (
        <SectionCard
          title="Credit Appraisal Memorandum"
          icon={<FileText className="w-4 h-4" />}
        >
          <CAMViewer report={data.cam_report} />
        </SectionCard>
      )}
    </div>
  );
}
