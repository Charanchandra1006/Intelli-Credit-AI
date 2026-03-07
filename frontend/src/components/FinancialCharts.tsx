"use client";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  Legend,
} from "recharts";
import { FinancialData, FinancialSentiment } from "@/types/analysis";
import { TrendingUp, FileText } from "lucide-react";

export function FinancialCharts({
  financialData,
  sentiment,
}: {
  financialData: FinancialData;
  sentiment: FinancialSentiment;
}) {
  const chartData = [
    { name: "Revenue", value: financialData.revenue },
    { name: "Profit", value: financialData.profit },
    { name: "Assets", value: financialData.assets },
    { name: "Liabilities", value: financialData.liabilities },
    { name: "Total Debt", value: financialData.total_debt },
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
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          {[
            { label: "Revenue", val: financialData.revenue },
            { label: "Net Profit", val: financialData.profit },
            { label: "Total Debt", val: financialData.total_debt },
            {
              label: "Equity",
              val:
                (financialData.assets || 0) - (financialData.liabilities || 0),
            },
          ].map((item, i) => (
            <div
              key={i}
              className="border border-slate-200 rounded-lg p-4 bg-slate-50"
            >
              <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1">
                {item.label}
              </p>
              <p className="text-xl font-bold text-slate-800">
                ${((item.val || 0) / 1000000).toFixed(1)}M
              </p>
            </div>
          ))}
        </div>

        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={chartData}
              margin={{ top: 10, right: 10, left: -20, bottom: 0 }}
            >
              <CartesianGrid
                strokeDasharray="3 3"
                vertical={false}
                stroke="#e2e8f0"
              />
              <XAxis
                dataKey="name"
                tick={{ fontSize: 12, fill: "#64748b" }}
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                tickFormatter={(val) => `$${val / 1000000}M`}
                tick={{ fontSize: 12, fill: "#64748b" }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip
                cursor={{ fill: "#f8fafc" }}
                formatter={(value: number) =>
                  `$${(value / 1000000).toFixed(2)}M`
                }
              />
              <Bar
                dataKey="value"
                fill="#3b82f6"
                radius={[4, 4, 0, 0]}
                maxBarSize={50}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>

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
