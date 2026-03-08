"use client";

import { FileText, Download, Printer } from "lucide-react";

// Detect line type for styling
function classifyLine(
  line: string,
):
  | "section"
  | "table-header"
  | "table-row"
  | "bullet"
  | "kv"
  | "blank"
  | "normal" {
  const trimmed = line.trim();
  if (!trimmed) return "blank";
  // Section heading: starts with digit + dot, or is ALL CAPS word sequence
  if (
    /^\d+\.\s+[A-Z\s&]+$/.test(trimmed) ||
    /^[A-Z][A-Z\s&\/]{5,}$/.test(trimmed)
  )
    return "section";
  // Table row: contains pipe characters
  if (trimmed.includes("|")) {
    // Separator row (dashes)
    if (/^[-|\s]+$/.test(trimmed)) return "blank";
    // Header: first pipe row after a section label usually
    return "table-row";
  }
  // Bullet point
  if (/^[-•]/.test(trimmed)) return "bullet";
  // Key : Value pair
  if (/^[A-Za-z\s]+:\s+.+/.test(trimmed) && trimmed.length < 100) return "kv";
  return "normal";
}

function TableRow({ line, isHeader }: { line: string; isHeader: boolean }) {
  const cells = line
    .split("|")
    .map((c) => c.trim())
    .filter((c) => c.length > 0);
  return (
    <tr
      className={
        isHeader ? "bg-slate-800 text-white" : "even:bg-slate-50 odd:bg-white"
      }
    >
      {cells.map((cell, i) =>
        isHeader ? (
          <th
            key={i}
            className="px-4 py-2 text-left text-xs font-semibold uppercase tracking-wider border border-slate-700"
          >
            {cell}
          </th>
        ) : (
          <td
            key={i}
            className="px-4 py-2 text-sm text-slate-700 border border-slate-200"
          >
            {cell}
          </td>
        ),
      )}
    </tr>
  );
}

function renderLines(lines: string[]) {
  const elements: React.ReactNode[] = [];
  let tableBuffer: string[] = [];
  let inTable = false;
  let tableHeaderSet = false;

  const flushTable = () => {
    if (tableBuffer.length === 0) return;
    elements.push(
      <div
        key={`table-${elements.length}`}
        className="overflow-x-auto my-4 rounded-lg border border-slate-300 shadow-sm"
      >
        <table className="w-full text-sm border-collapse">
          <tbody>
            {tableBuffer.map((row, i) => (
              <TableRow key={i} line={row} isHeader={i === 0} />
            ))}
          </tbody>
        </table>
      </div>,
    );
    tableBuffer = [];
    inTable = false;
    tableHeaderSet = false;
  };

  lines.forEach((line, idx) => {
    const type = classifyLine(line);
    const trimmed = line.trim();

    if (type === "table-row") {
      inTable = true;
      tableBuffer.push(trimmed);
      return;
    }

    if (inTable) flushTable();

    if (type === "blank") {
      elements.push(<div key={idx} className="h-2" />);
    } else if (type === "section") {
      elements.push(
        <div key={idx} className="mt-8 mb-3">
          <h2 className="text-sm font-bold uppercase tracking-widest text-slate-900 border-b-2 border-slate-800 pb-2">
            {trimmed}
          </h2>
        </div>,
      );
    } else if (type === "bullet") {
      elements.push(
        <div key={idx} className="flex gap-2 items-start my-1 ml-4">
          <span className="text-slate-400 mt-1 text-xs">▸</span>
          <p className="text-sm text-slate-700 leading-relaxed">
            {trimmed.replace(/^[-•]\s*/, "")}
          </p>
        </div>,
      );
    } else if (type === "kv") {
      const colonIdx = trimmed.indexOf(":");
      const key = trimmed.substring(0, colonIdx).trim();
      const val = trimmed.substring(colonIdx + 1).trim();
      elements.push(
        <div key={idx} className="flex gap-2 my-0.5 ml-2">
          <span className="text-xs font-semibold text-slate-500 w-48 shrink-0">
            {key}:
          </span>
          <span className="text-sm text-slate-800 font-medium">{val}</span>
        </div>,
      );
    } else {
      elements.push(
        <p key={idx} className="text-sm text-slate-700 leading-relaxed my-1">
          {trimmed}
        </p>,
      );
    }
  });

  if (inTable) flushTable();
  return elements;
}

export function CAMViewer({ report }: { report: string }) {
  const lines = report.split("\n");

  const handleDownload = () => {
    const blob = new Blob([report], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "Credit_Appraisal_Memorandum.txt";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const handlePrint = () => window.print();

  return (
    <div className="bg-white border rounded-xl shadow-sm overflow-hidden flex flex-col">
      {/* Header bar */}
      <div className="px-6 py-4 border-b border-slate-200 bg-slate-900 text-white flex items-center justify-between">
        <h3 className="text-sm font-semibold tracking-tight flex items-center gap-2">
          <FileText className="w-4 h-4 text-indigo-400" />
          Credit Appraisal Memorandum
          <span className="ml-2 text-xs bg-indigo-500/20 text-indigo-300 border border-indigo-400/30 px-2 py-0.5 rounded-full font-medium">
            CONFIDENTIAL
          </span>
        </h3>
        <div className="flex items-center gap-2">
          <button
            onClick={handlePrint}
            className="flex items-center gap-1.5 text-xs font-semibold bg-white/10 hover:bg-white/20 transition-colors border border-white/20 px-3 py-1.5 rounded-lg text-white"
          >
            <Printer className="w-3.5 h-3.5" /> Print
          </button>
          <button
            onClick={handleDownload}
            className="flex items-center gap-1.5 text-xs font-semibold bg-indigo-600 hover:bg-indigo-700 transition-colors px-3 py-1.5 rounded-lg text-white"
          >
            <Download className="w-3.5 h-3.5" /> Export CAM
          </button>
        </div>
      </div>

      {/* Document body */}
      <div className="p-8 bg-[#fafafa] max-h-[700px] overflow-y-auto">
        {/* Watermark strip */}
        <div className="text-center mb-6 pb-4 border-b border-slate-200">
          <p className="text-xs font-bold uppercase tracking-widest text-slate-400">
            Confidential — For Credit Committee Use Only
          </p>
          <p className="text-lg font-bold text-slate-900 mt-1">
            Credit Appraisal Memorandum
          </p>
          <p className="text-xs text-slate-500">
            Generated by Intelli-Credit AI Risk Engine
          </p>
        </div>

        {/* Rendered content */}
        <div className="font-mono-ish">{renderLines(lines)}</div>
      </div>
    </div>
  );
}
