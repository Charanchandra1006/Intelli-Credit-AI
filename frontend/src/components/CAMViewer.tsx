"use client";

import { FileType, Download } from "lucide-react";

export function CAMViewer({ report }: { report: string }) {
  const downloadReport = () => {
    const blob = new Blob([report], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "Credit_Appraisal_Memo.txt";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return (
    <div className="bg-white border rounded-xl shadow-sm overflow-hidden flex flex-col">
      <div className="px-6 py-4 border-b border-slate-100 bg-slate-900 text-white flex items-center justify-between">
        <h3 className="text-lg font-semibold tracking-tight flex items-center gap-2">
          <FileType className="w-5 h-5 text-indigo-400" />
          GenAI Credit Appraisal Memo
        </h3>
        <button
          onClick={downloadReport}
          className="flex items-center gap-1.5 text-xs font-semibold bg-white/10 hover:bg-white/20 transition-colors border border-white/20 px-3 py-1.5 rounded-lg text-white"
        >
          <Download className="w-3.5 h-3.5" /> Export CAM
        </button>
      </div>

      <div className="p-8 prose prose-slate prose-sm max-w-none bg-[#fafafa]">
        {report.split("\n").map((line, i) => {
          // Add some simple styling cues for the markdown-like content
          const isHeader =
            line.match(/^[1-9]\.|^#/) ||
            line.includes("Overview") ||
            line.includes("Analysis");
          const isBold = line.includes(":");

          return (
            <p
              key={i}
              className={`my-1 font-medium ${isHeader ? "text-slate-900 font-bold text-lg mt-5 border-b pb-1" : "text-slate-700"} ${isBold && !isHeader ? "font-semibold text-slate-800" : ""}`}
            >
              {line}
            </p>
          );
        })}
      </div>
    </div>
  );
}
