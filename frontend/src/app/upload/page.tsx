"use client";

import { FileUpload } from "@/components/FileUpload";

export default function UploadPage() {
  return (
    <div className="flex flex-col items-center justify-center min-h-[calc(100vh-80px)] p-6 bg-slate-50">
      <div className="max-w-xl w-full">
        <div className="text-center mb-10">
          <h2 className="text-3xl font-bold tracking-tight text-slate-900 mb-3">
            Corporate Credit Analysis
          </h2>
          <p className="text-slate-500">
            Upload financial documents to initiate AI-powered risk assessment
            and generate a Credit Appraisal Memo.
          </p>
        </div>
        <FileUpload />
      </div>
    </div>
  );
}
