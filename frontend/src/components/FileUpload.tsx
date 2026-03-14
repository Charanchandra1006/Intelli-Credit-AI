"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { UploadCloud, File as FileIcon, AlertCircle } from "lucide-react";
import { runCreditAnalysis } from "@/lib/api";
import { queryClient } from "@/lib/queryClient";
import { AnalysisProgress } from "@/components/AnalysisProgress";

export function FileUpload() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [companyName, setCompanyName] = useState("");
  const [isHovering, setIsHovering] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [requestId, setRequestId] = useState<string>("");
  const [error, setError] = useState("");

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsHovering(false);
    setError("");
    const droppedFile = e.dataTransfer.files[0];
    if (droppedFile?.type !== "application/pdf") {
      setError("Please upload a valid PDF document.");
      return;
    }
    setFile(droppedFile);
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setError("");
    const selectedFile = e.target.files?.[0];
    if (selectedFile?.type !== "application/pdf") {
      setError("Please upload a valid PDF document.");
      return;
    }
    if (selectedFile) setFile(selectedFile);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file || !companyName.trim()) {
      setError("Company name and document are required.");
      return;
    }

    // Generate a request_id upfront so we can start polling immediately
    const reqId = crypto.randomUUID().replace(/-/g, "");
    setRequestId(reqId);
    setIsUploading(true);
    setError("");

    try {
      const result = await runCreditAnalysis(file, companyName, reqId);
      queryClient.setQueryData(["creditAnalysis", companyName], result);
      if (typeof window !== "undefined") {
        localStorage.setItem("current_analysis_company", companyName);
      }
      router.push("/analysis");
    } catch (err: any) {
      const msg =
        err?.message ||
        "Analysis failed. Please check the document and try again.";
      setError(msg);
      setIsUploading(false);
      setRequestId("");
    }
  };

  // Show progress tracker overlay during analysis
  if (isUploading && requestId) {
    return (
      <div className="space-y-4">
        <div className="bg-white border rounded-xl shadow-sm p-6 text-center">
          <p className="text-sm font-semibold text-slate-700 mb-1">
            Analysing: <span className="text-indigo-600">{companyName}</span>
          </p>
          <p className="text-xs text-slate-400">{file?.name}</p>
        </div>
        <AnalysisProgress requestId={requestId} onComplete={() => {}} />
      </div>
    );
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="bg-white border rounded-xl shadow-sm p-8"
    >
      {error && (
        <div className="mb-6 bg-red-50 text-red-600 p-4 border border-red-100 rounded-lg flex items-center gap-2 text-sm">
          <AlertCircle className="w-5 h-5 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Company Name */}
      <div className="mb-6">
        <label className="block text-sm font-semibold text-slate-700 mb-2">
          Company Name
        </label>
        <input
          type="text"
          value={companyName}
          onChange={(e) => setCompanyName(e.target.value)}
          placeholder="e.g. Reliance Industries Ltd."
          className="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-lg
            focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:bg-white
            transition-all shadow-sm text-sm"
        />
      </div>

      {/* File Drop Zone */}
      <div className="mb-8">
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
          className={`border-2 border-dashed rounded-xl p-8 text-center transition-all
            ${isHovering ? "border-indigo-500 bg-indigo-50/50" : "border-slate-200 bg-slate-50"}
            ${file ? "border-indigo-400 bg-indigo-50/30" : ""}`}
        >
          <input
            type="file"
            id="file-upload"
            className="hidden"
            accept="application/pdf"
            onChange={handleFileChange}
          />
          {file ? (
            <div className="flex justify-center items-center gap-3">
              <FileIcon className="w-8 h-8 text-indigo-500" />
              <div className="text-left">
                <p className="text-sm font-medium text-slate-900">
                  {file.name}
                </p>
                <p className="text-xs text-slate-500">
                  {(file.size / 1024 / 1024).toFixed(2)} MB
                </p>
              </div>
              <button
                type="button"
                onClick={(e) => {
                  e.preventDefault();
                  setFile(null);
                }}
                className="ml-4 text-xs text-red-500 font-semibold hover:underline"
              >
                Remove
              </button>
            </div>
          ) : (
            <label
              htmlFor="file-upload"
              className="cursor-pointer flex flex-col items-center"
            >
              <div className="w-14 h-14 bg-white shadow-sm border rounded-full flex items-center justify-center mb-4">
                <UploadCloud className="w-6 h-6 text-slate-400" />
              </div>
              <p className="text-sm font-semibold text-indigo-600 hover:text-indigo-500">
                Click to upload{" "}
                <span className="text-slate-500 font-normal">
                  or drag and drop
                </span>
              </p>
              <p className="text-xs text-slate-400 mt-2">
                Annual Reports, Balance Sheets (PDF only, up to 500 pages)
              </p>
            </label>
          )}
        </div>
      </div>

      <button
        type="submit"
        disabled={!file || !companyName.trim()}
        className="w-full bg-slate-900 hover:bg-slate-800 disabled:bg-slate-300
          disabled:cursor-not-allowed text-white font-medium py-3.5 px-4 rounded-lg
          flex items-center justify-center gap-2 transition-colors shadow-sm text-sm"
      >
        Run Intelli-Credit Analysis
      </button>
    </form>
  );
}
