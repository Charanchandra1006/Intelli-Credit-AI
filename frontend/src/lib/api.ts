import { CreditAnalysisResult } from "@/types/analysis";

export const runCreditAnalysis = async (
  file: File,
  companyName: string,
): Promise<CreditAnalysisResult> => {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("company_name", companyName);

  const response = await fetch("http://localhost:8000/analyze-company", {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    let errorDetail = `HTTP ${response.status}`;
    try {
      const errorBody = await response.json();
      const detail = errorBody?.detail;
      if (typeof detail === "string") {
        errorDetail = detail;
      } else if (detail?.error) {
        errorDetail = detail.error;
        if (detail.missing_fields?.length) {
          errorDetail += ` (Missing: ${detail.missing_fields.join(", ")})`;
        }
      }
    } catch {
      // ignore JSON parse errors on error body
    }
    throw new Error(errorDetail);
  }

  return response.json();
};
