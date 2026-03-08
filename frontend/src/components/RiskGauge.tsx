"use client";

import { PieChart, Pie, Cell, ResponsiveContainer } from "recharts";
import { AlertTriangle, Info } from "lucide-react";

export function RiskGauge({
  score,
  defaultProb,
  fraudRisk,
  topFactors,
  creditRating,
}: {
  score: number;
  defaultProb: number;
  fraudRisk: string;
  topFactors: string[];
  creditRating?: string;
}) {
  const getColor = (s: number) => {
    if (s <= 40) return "#22c55e";
    if (s <= 70) return "#eab308";
    return "#ef4444";
  };

  const getLabel = (s: number) => {
    if (s <= 40) return "Low Risk";
    if (s <= 70) return "Moderate Risk";
    return "High Risk";
  };

  const color = getColor(score);
  const data = [
    { name: "Score", value: score },
    { name: "Remaining", value: 100 - score },
  ];

  return (
    <div className="bg-white border rounded-xl shadow-sm p-6">
      <h3 className="text-lg font-semibold tracking-tight text-slate-900 flex items-center gap-2">
        <AlertTriangle className="w-5 h-5 text-slate-500" />
        AI Credit Risk Score
      </h3>

      <div className="h-48 relative mt-4">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              cx="50%"
              cy="100%"
              startAngle={180}
              endAngle={0}
              innerRadius={70}
              outerRadius={90}
              paddingAngle={0}
              dataKey="value"
              stroke="none"
              cornerRadius={4}
            >
              <Cell fill={color} />
              <Cell fill="#f1f5f9" />
            </Pie>
          </PieChart>
        </ResponsiveContainer>
        <div className="absolute inset-0 flex flex-col items-center justify-end pb-4">
          <span
            className="text-4xl font-black text-slate-900"
            style={{ color }}
          >
            {score}
          </span>
          <span className="text-sm font-semibold uppercase tracking-wider text-slate-500 mt-1">
            {getLabel(score)}
          </span>
        </div>
      </div>

      <div className="mt-6 space-y-4">
        {creditRating && (
          <div className="flex justify-between items-center py-2 border-b border-slate-100">
            <span className="text-sm font-medium text-slate-600">
              Credit Rating
            </span>
            <span className="text-sm font-bold text-slate-900 border rounded px-2 py-0.5 bg-blue-50 text-blue-700">
              {creditRating}
            </span>
          </div>
        )}
        <div className="flex justify-between items-center py-2 border-b border-slate-100">
          <span className="text-sm font-medium text-slate-600">
            Default Probability
          </span>
          <span className="text-sm font-bold text-slate-900 border rounded px-2 py-0.5 bg-slate-50">
            {(defaultProb * 100).toFixed(1)}%
          </span>
        </div>
        <div className="flex justify-between items-center py-2 border-b border-slate-100">
          <span className="text-sm font-medium text-slate-600">
            Fraud Anomaly Risk
          </span>
          <span
            className={`text-sm font-bold border rounded px-2 py-0.5 capitalize ${fraudRisk.toLowerCase() === "low" ? "bg-green-50 text-green-700 border-green-200" : "bg-red-50 text-red-700 border-red-200"}`}
          >
            {fraudRisk}
          </span>
        </div>

        <div className="pt-2">
          <span className="text-xs font-bold text-slate-500 uppercase tracking-widest flex items-center gap-1 mb-2">
            <Info className="w-3 h-3" /> Top SHAP Risk Factors
          </span>
          <div className="flex flex-wrap gap-2">
            {topFactors.map((f, i) => (
              <span
                key={i}
                className="text-xs font-semibold bg-slate-100 border text-slate-600 px-2.5 py-1 rounded shadow-sm"
              >
                {f}
              </span>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
