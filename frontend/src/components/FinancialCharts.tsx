"use client";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import { FinancialData, FinancialSentiment } from "@/types/analysis";
import { TrendingUp, FileText } from "lucide-react";

// Smart formatter: auto-scales to Cr / Lakh / K based on magnitude
function formatAmount(val: number): string {
  const abs = Math.abs(val);
  if (abs >= 10_000_000) return `₹${(val / 10_000_000).toFixed(2)} Cr`;
  if (abs >= 100_000) return `₹${(val / 100_000).toFixed(2)} L`;
  if (abs >= 1_000) return `₹${(val / 1_000).toFixed(2)} K`;
  return `₹${val.toFixed(0)}`;
}

export function FinancialCharts({
  financialData,
  sentiment,
}: {
  financialData: FinancialData;
  sentiment: FinancialSentiment;
}) {
  // Use net_profit (new field), fallback to profit (old field) for compatibility
  const netProfit = financialData.net_profit ?? financialData.profit ?? 0;
  const equity = financialData.equity ?? 0;
  const revenue = financialData.revenue ?? 0;
  const totalDebt = financialData.total_debt ?? 0;
  const ocf = financialData.operating_cash_flow ?? 0;

  const chartData = [
    { name: "Revenue", value: revenue },
    { name: "Net Profit", value: netProfit },
    { name: "Equity", value: equity },
    { name: "Total Debt", value: totalDebt },
    { name: "Op. CF", value: ocf },
  ].filter((d) => d.value !== 0);

  const summaryCards = [
    { label: "Revenue", val: revenue },
    { label: "Net Profit", val: netProfit },
    { label: "Total Debt", val: totalDebt },
    { label: "Equity", val: equity },
  ];

  return (
    <div className="bg-white border rounded-xl shadow-sm overflow-hidden flex flex-col">
      <div className="px-6 py-5 border-b border-slate-100 flex items-center justify-between">
        <h3 className="text-lg font-semibold tracking-tight text-slate-900 flex items-center gap-2">
          <TrendingUp className="w-5 h-5 text-blue-500" />
          Financial Health Overview
        </h3>
      </div>

      <div className="p-6">
        {/* Summary cards */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          {summaryCards.map((item, i) => (
            <div
              key={i}
              className="border border-slate-200 rounded-lg p-4 bg-slate-50"
            >
              <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1">
                {item.label}
              </p>
              <p
                className={`text-lg font-bold ${
                  item.val < 0 ? "text-rose-600" : "text-slate-800"
                }`}
              >
                {item.val !== 0 ? formatAmount(item.val) : "Nil"}
              </p>
            </div>
          ))}
        </div>

        {/* Bar chart */}
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={chartData}
              margin={{ top: 10, right: 10, left: 10, bottom: 0 }}
            >
              <CartesianGrid
                strokeDasharray="3 3"
                vertical={false}
                stroke="#e2e8f0"
              />
              <XAxis
                dataKey="name"
                tick={{ fontSize: 11, fill: "#64748b" }}
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                tickFormatter={(val) => formatAmount(val)}
                tick={{ fontSize: 11, fill: "#64748b" }}
                axisLine={false}
                tickLine={false}
                width={80}
              />
              <Tooltip
                cursor={{ fill: "#f8fafc" }}
                formatter={(value: number) => [formatAmount(value), "Amount"]}
              />
              <Bar
                dataKey="value"
                fill="#3b82f6"
                radius={[4, 4, 0, 0]}
                maxBarSize={60}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* FinBERT Sentiment */}
        <div className="mt-8 pt-6 border-t border-slate-100">
          <span className="text-xs font-bold text-slate-500 uppercase tracking-widest flex items-center gap-1 mb-4">
            <FileText className="w-4 h-4" /> FinBERT NLP Sentiment
          </span>
          <div className="flex h-4 overflow-hidden rounded-full border mb-2">
            <div
              style={{ width: `${sentiment.positive * 100}%` }}
              className="bg-emerald-500 h-full"
            />
            <div
              style={{ width: `${sentiment.neutral * 100}%` }}
              className="bg-slate-300 h-full"
            />
            <div
              style={{ width: `${sentiment.negative * 100}%` }}
              className="bg-rose-500 h-full"
            />
          </div>
          <div className="flex justify-between text-xs font-semibold">
            <span className="text-emerald-700">
              Positive {(sentiment.positive * 100).toFixed(1)}%
            </span>
            <span className="text-slate-600">
              Neutral {(sentiment.neutral * 100).toFixed(1)}%
            </span>
            <span className="text-rose-700">
              Negative {(sentiment.negative * 100).toFixed(1)}%
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
