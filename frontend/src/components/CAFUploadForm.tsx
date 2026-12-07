"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import {
  UploadCloud,
  File as FileIcon,
  AlertCircle,
  ChevronRight,
  ChevronLeft,
  Building2,
  TrendingUp,
  IndianRupee,
  Clock,
  Percent,
  Shield,
} from "lucide-react";
import {
  API_BASE,
  extractErrorMessage,
  saveAnalysisResult,
} from "@/lib/api";
import { AnalysisProgress } from "@/components/AnalysisProgress";

const fmt = (n: number) =>
  n >= 1e7
    ? `₹${(n / 1e7).toFixed(2)} Cr`
    : n >= 1e5
      ? `₹${(n / 1e5).toFixed(2)} L`
      : `₹${n.toLocaleString()}`;

interface CAFFormState {
  // Step 1 — Document
  companyName: string;
  file: File | null;
  // Step 2 — CAF Data
  declaredRevenue: string;
  declaredDebt: string;
  requestedLoanAmount: string;
  tenureMonths: string;
  interestRatePercent: string;
  collateralValue: string;
  // Step 2 — Optional Due Diligence & Structured Files
  fieldNotes: string;
  gstFile: File | null;
  bankFile: File | null;
}

const INITIAL: CAFFormState = {
  companyName: "",
  file: null,
  declaredRevenue: "",
  declaredDebt: "",
  requestedLoanAmount: "",
  tenureMonths: "60",
  interestRatePercent: "10",
  collateralValue: "",
  fieldNotes: "",
  gstFile: null,
  bankFile: null,
};

export function CAFUploadForm() {
  const router = useRouter();
  const [step, setStep] = useState<1 | 2>(1);
  const [form, setForm] = useState<CAFFormState>(INITIAL);
  const [isHovering, setIsHovering] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [requestId, setRequestId] = useState("");
  const [error, setError] = useState("");

  const set = (k: keyof CAFFormState, v: string | File | null) =>
    setForm((f) => ({ ...f, [k]: v }));

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsHovering(false);
    setError("");
    const f = e.dataTransfer.files[0];
    if (f?.type !== "application/pdf") {
      setError("PDF files only.");
      return;
    }
    set("file", f);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.file || !form.companyName.trim() || !form.requestedLoanAmount) {
      setError("Company name, PDF, and loan amount are required.");
      return;
    }
    const reqId = crypto.randomUUID().replace(/-/g, "");
    setRequestId(reqId);
    setIsUploading(true);
    setError("");

    const formData = new FormData();
    formData.append("file", form.file);
    formData.append("company_name", form.companyName.trim());
    formData.append("request_id", reqId);
    formData.append("declared_revenue", form.declaredRevenue || "0");
    formData.append("declared_debt", form.declaredDebt || "0");
    formData.append("requested_loan_amount", form.requestedLoanAmount);
    formData.append("tenure_months", form.tenureMonths);
    formData.append("interest_rate_percent", form.interestRatePercent);
    formData.append("collateral_value", form.collateralValue || "0");
    if (form.fieldNotes.trim()) {
      formData.append("field_notes", form.fieldNotes.trim());
    }
    if (form.gstFile) {
      formData.append("gst_file", form.gstFile);
    }
    if (form.bankFile) {
      formData.append("bank_file", form.bankFile);
    }

    try {
      const res = await fetch(`${API_BASE}/analyze-caf`, {
        method: "POST",
        body: formData,
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(extractErrorMessage(err, res.status));
      }
      const result = await res.json();
      saveAnalysisResult(form.companyName, result);
      router.push("/analysis");
    } catch (err: any) {
      setError(err?.message || "Analysis failed. Please try again.");
      setIsUploading(false);
      setRequestId("");
    }
  };

  // Progress overlay
  if (isUploading && requestId) {
    return (
      <div className="space-y-4">
        <div className="bg-white border rounded-xl shadow-sm p-5 text-center">
          <p className="text-sm font-semibold text-slate-700">
            Analysing:{" "}
            <span className="text-indigo-600">{form.companyName}</span>
          </p>
          <p className="text-xs text-slate-400 mt-0.5">{form.file?.name}</p>
        </div>
        <AnalysisProgress requestId={requestId} onComplete={() => {}} />
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-5">
      {/* Step indicator */}
      <div className="flex items-center gap-3 mb-1">
        {[1, 2].map((s) => (
          <div key={s} className="flex items-center gap-2">
            <div
              className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold transition-colors
              ${step >= s ? "bg-indigo-600 text-white" : "bg-slate-100 text-slate-400"}`}
            >
              {s}
            </div>
            <span
              className={`text-xs font-medium ${step >= s ? "text-indigo-600" : "text-slate-400"}`}
            >
              {s === 1 ? "Document" : "Loan Details"}
            </span>
            {s < 2 && <ChevronRight className="w-3.5 h-3.5 text-slate-300" />}
          </div>
        ))}
      </div>

      {error && (
        <div className="bg-red-50 border border-red-100 rounded-lg p-3 flex items-start gap-2 text-sm text-red-600">
          <AlertCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* ── STEP 1: Document ─────────────────────────────────────────── */}
      {step === 1 && (
        <div className="bg-white border rounded-xl shadow-sm p-6 space-y-5">
          <div>
            <label className="block text-sm font-semibold text-slate-700 mb-2">
              <Building2 className="inline w-4 h-4 mr-1 text-indigo-500" />
              Company Name
            </label>
            <input
              type="text"
              value={form.companyName}
              onChange={(e) => set("companyName", e.target.value)}
              placeholder="e.g. Reliance Industries Ltd."
              className="w-full px-4 py-2.5 bg-slate-50 border border-slate-200 rounded-lg text-sm
                focus:outline-none focus:ring-2 focus:ring-indigo-400 focus:bg-white transition-all"
            />
          </div>

          <div>
            <label className="block text-sm font-semibold text-slate-700 mb-2">
              Annual Report (PDF)
            </label>
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setIsHovering(true);
              }}
              onDragLeave={() => setIsHovering(false)}
              onDrop={handleDrop}
              className={`border-2 border-dashed rounded-xl p-7 text-center transition-all
                ${isHovering ? "border-indigo-400 bg-indigo-50/50" : "border-slate-200 bg-slate-50"}
                ${form.file ? "border-indigo-300 bg-indigo-50/20" : ""}`}
            >
              <input
                type="file"
                id="file-upload"
                className="hidden"
                accept="application/pdf"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f?.type !== "application/pdf") {
                    setError("PDF only.");
                    return;
                  }
                  setError("");
                  set("file", f ?? null);
                }}
              />
              {form.file ? (
                <div className="flex justify-center items-center gap-3">
                  <FileIcon className="w-7 h-7 text-indigo-500" />
                  <div className="text-left">
                    <p className="text-sm font-medium text-slate-900">
                      {form.file.name}
                    </p>
                    <p className="text-xs text-slate-400">
                      {(form.file.size / 1024 / 1024).toFixed(2)} MB
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => set("file", null)}
                    className="text-xs text-red-400 font-semibold hover:underline ml-3"
                  >
                    Remove
                  </button>
                </div>
              ) : (
                <label
                  htmlFor="file-upload"
                  className="cursor-pointer flex flex-col items-center gap-2"
                >
                  <UploadCloud className="w-8 h-8 text-slate-300" />
                  <span className="text-sm text-indigo-600 font-medium">
                    Click to upload
                    <span className="text-slate-400 font-normal">
                      {" "}
                      or drag & drop
                    </span>
                  </span>
                  <span className="text-xs text-slate-400">
                    Annual Reports, Balance Sheets (PDF)
                  </span>
                </label>
              )}
            </div>
          </div>

          <div className="flex gap-3 mt-4">
            <button
              type="button"
              disabled={!form.file || !form.companyName.trim() || isUploading}
              onClick={() => setStep(2)}
              className="flex-1 bg-indigo-600 hover:bg-indigo-700 disabled:bg-slate-200 disabled:text-slate-400
                text-white font-semibold py-3 rounded-lg text-sm flex items-center justify-center gap-2 transition-colors"
            >
              <ChevronRight className="w-4 h-4" /> Continue to Loan Details
            </button>
            <button
              type="button"
              disabled={!form.file || !form.companyName.trim() || isUploading}
              onClick={async () => {
                const reqId = crypto.randomUUID().replace(/-/g, "");
                setRequestId(reqId);
                setIsUploading(true);
                setError("");

                const formData = new FormData();
                if (form.file) formData.append("file", form.file);
                formData.append("company_name", form.companyName.trim());
                formData.append("request_id", reqId);

                try {
                  const res = await fetch(`${API_BASE}/analyze-company`, {
                    method: "POST",
                    body: formData,
                  });
                  if (!res.ok) {
                    const err = await res.json().catch(() => ({}));
                    throw new Error(extractErrorMessage(err, res.status));
                  }
                  const result = await res.json();
                  saveAnalysisResult(form.companyName, result);
                  router.push("/analysis");
                } catch (err: any) {
                  setError(
                    err?.message || "Analysis failed. Please try again.",
                  );
                  setIsUploading(false);
                  setRequestId("");
                }
              }}
              className="flex-1 bg-slate-900 hover:bg-slate-800 disabled:bg-slate-200 disabled:text-slate-400
                text-white font-semibold py-3 rounded-lg text-sm flex items-center justify-center gap-2 transition-colors"
            >
              Skip CAF & Analyze PDF Only <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}

      {/* ── STEP 2: CAF / Loan Details ────────────────────────────────── */}
      {step === 2 && (
        <div className="bg-white border rounded-xl shadow-sm p-6 space-y-5">
          <h3 className="text-sm font-bold text-slate-800 border-b pb-2">
            Declared Financial Information
          </h3>

          <div className="grid grid-cols-2 gap-4">
            <CAFField
              label="Declared Revenue (₹)"
              icon={<TrendingUp className="w-3.5 h-3.5" />}
              value={form.declaredRevenue}
              onChange={(v) => set("declaredRevenue", v)}
              placeholder="e.g. 9000000000000"
              hint="From your books"
            />
            <CAFField
              label="Declared Existing Debt (₹)"
              icon={<IndianRupee className="w-3.5 h-3.5" />}
              value={form.declaredDebt}
              onChange={(v) => set("declaredDebt", v)}
              placeholder="0 if debt-free"
              hint="Total outstanding debt"
            />
          </div>

          <h3 className="text-sm font-bold text-slate-800 border-b pb-2 pt-1">
            Loan Request
          </h3>

          <div className="grid grid-cols-2 gap-4">
            <CAFField
              label="Loan Amount Requested (₹)"
              icon={<IndianRupee className="w-3.5 h-3.5" />}
              value={form.requestedLoanAmount}
              onChange={(v) => set("requestedLoanAmount", v)}
              placeholder="e.g. 500000000"
              hint="Principal amount"
              required
            />
            <CAFField
              label="Tenure (months)"
              icon={<Clock className="w-3.5 h-3.5" />}
              value={form.tenureMonths}
              onChange={(v) => set("tenureMonths", v)}
              placeholder="60"
              hint="Repayment period"
            />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <CAFField
              label="Interest Rate (%)"
              icon={<Percent className="w-3.5 h-3.5" />}
              value={form.interestRatePercent}
              onChange={(v) => set("interestRatePercent", v)}
              placeholder="10.5"
              hint="Annual rate"
            />
            <CAFField
              label="Collateral Value (₹)"
              icon={<Shield className="w-3.5 h-3.5" />}
              value={form.collateralValue}
              onChange={(v) => set("collateralValue", v)}
              placeholder="e.g. 750000000"
              hint="Market value of security"
            />
          </div>

          {/* Quick preview */}
          {form.requestedLoanAmount && form.collateralValue && (
            <div className="bg-slate-50 border rounded-lg p-3 text-xs text-slate-600 flex gap-6">
              <span>
                Loan: <strong>{fmt(+form.requestedLoanAmount)}</strong>
              </span>
              <span>
                Collateral: <strong>{fmt(+form.collateralValue)}</strong>
              </span>
              <span>
                LTV est:{" "}
                <strong>
                  {(
                    (+form.requestedLoanAmount / +form.collateralValue) *
                    100
                  ).toFixed(1)}
                  %
                </strong>
              </span>
            </div>
          )}

          {/* Optional Due Diligence & Banking Inputs */}
          <div className="border-t pt-4 space-y-3">
            <h3 className="text-xs font-bold text-slate-600 uppercase tracking-wide">
              Optional Due Diligence & Structured Feeds
            </h3>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">
                Field Visit / Credit Officer Notes
              </label>
              <textarea
                rows={2}
                value={form.fieldNotes}
                onChange={(e) => set("fieldNotes", e.target.value)}
                placeholder="e.g. Plant operating at 80% capacity, strong order book"
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs
                  focus:outline-none focus:ring-2 focus:ring-indigo-400 focus:bg-white transition-all"
              />
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">
                  GST Returns (CSV / JSON)
                </label>
                <input
                  type="file"
                  accept=".csv,.json,text/csv,application/json"
                  onChange={(e) => set("gstFile", e.target.files?.[0] ?? null)}
                  className="w-full text-xs text-slate-500 file:mr-2 file:py-1.5 file:px-3 file:rounded-md
                    file:border-0 file:text-xs file:font-semibold file:bg-indigo-50 file:text-indigo-600
                    hover:file:bg-indigo-100"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">
                  Bank Statement (CSV / JSON)
                </label>
                <input
                  type="file"
                  accept=".csv,.json,text/csv,application/json"
                  onChange={(e) => set("bankFile", e.target.files?.[0] ?? null)}
                  className="w-full text-xs text-slate-500 file:mr-2 file:py-1.5 file:px-3 file:rounded-md
                    file:border-0 file:text-xs file:font-semibold file:bg-indigo-50 file:text-indigo-600
                    hover:file:bg-indigo-100"
                />
              </div>
            </div>
          </div>

          <div className="flex gap-3">
            <button
              type="button"
              onClick={() => setStep(1)}
              className="flex-1 border border-slate-200 text-slate-600 py-3 rounded-lg text-sm
                font-medium hover:bg-slate-50 transition-colors flex items-center justify-center gap-2"
            >
              <ChevronLeft className="w-4 h-4" /> Back
            </button>
            <button
              type="submit"
              disabled={!form.requestedLoanAmount}
              className="flex-[2] bg-slate-900 hover:bg-slate-800 disabled:bg-slate-200
                text-white disabled:text-slate-400 font-semibold py-3 rounded-lg text-sm
                flex items-center justify-center gap-2 transition-colors"
            >
              Run Full Credit Analysis
            </button>
          </div>
        </div>
      )}
    </form>
  );
}

function CAFField({
  label,
  icon,
  value,
  onChange,
  placeholder,
  hint,
  required,
}: {
  label: string;
  icon: React.ReactNode;
  value: string;
  onChange: (v: string) => void;
  placeholder: string;
  hint?: string;
  required?: boolean;
}) {
  return (
    <div>
      <label className="block text-xs font-semibold text-slate-600 mb-1.5 flex items-center gap-1">
        <span className="text-indigo-400">{icon}</span>
        {label}
        {required && <span className="text-red-400">*</span>}
      </label>
      <input
        type="number"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-sm
          focus:outline-none focus:ring-2 focus:ring-indigo-400 focus:bg-white transition-all"
      />
      {hint && <p className="text-[10px] text-slate-400 mt-0.5">{hint}</p>}
    </div>
  );
}
