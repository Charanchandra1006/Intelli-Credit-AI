import {
  ApplicationDetailResponse,
  ApplicationSummary,
  CreditAnalysisResult,
} from "@/types/analysis";
import { queryClient } from "@/lib/queryClient";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export function extractErrorMessage(errorBody: any, status: number): string {
  const detail = errorBody?.detail;
  if (typeof detail === "string" && detail.trim()) {
    return detail;
  }
  if (detail && typeof detail === "object") {
    let msg =
      detail.message || detail.error || detail.detail || `HTTP ${status}`;
    if (Array.isArray(detail.missing_fields) && detail.missing_fields.length) {
      msg += ` (Missing: ${detail.missing_fields.join(", ")})`;
    }
    return String(msg);
  }
  return errorBody?.message || `HTTP ${status}`;
}

export function saveAnalysisResult(
  companyName: string,
  result: CreditAnalysisResult,
): void {
  const company = companyName.trim();
  queryClient.setQueryData(["creditAnalysis", company], result);
  if (typeof window !== "undefined") {
    localStorage.setItem("current_analysis_company", company);
    try {
      sessionStorage.setItem(
        `credit_analysis_${company}`,
        JSON.stringify(result),
      );
    } catch {
      // Ignore sessionStorage quota issues
    }
  }
}

export function loadAnalysisResult(
  companyName: string,
): CreditAnalysisResult | undefined {
  const company = companyName.trim();
  if (!company) return undefined;
  const cached = queryClient.getQueryData<CreditAnalysisResult>([
    "creditAnalysis",
    company,
  ]);
  if (cached) return cached;
  if (typeof window !== "undefined") {
    try {
      const raw = sessionStorage.getItem(`credit_analysis_${company}`);
      if (raw) {
        const parsed = JSON.parse(raw) as CreditAnalysisResult;
        queryClient.setQueryData(["creditAnalysis", company], parsed);
        return parsed;
      }
    } catch {
      // Ignore parse errors
    }
  }
  return undefined;
}

export function clearAnalysisResult(companyName: string): void {
  const company = companyName.trim();
  queryClient.removeQueries({ queryKey: ["creditAnalysis", company] });
  if (typeof window !== "undefined") {
    localStorage.removeItem("current_analysis_company");
    sessionStorage.removeItem(`credit_analysis_${company}`);
  }
}

export const runCreditAnalysis = async (
  file: File,
  companyName: string,
  requestId?: string,
): Promise<CreditAnalysisResult> => {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("company_name", companyName);
  // Send the client-generated ID so backend registers progress under this exact ID
  if (requestId) formData.append("request_id", requestId);

  const response = await fetch(`${API_BASE}/analyze-company`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    let errorDetail = `HTTP ${response.status}`;
    try {
      const errorBody = await response.json();
      errorDetail = extractErrorMessage(errorBody, response.status);
    } catch {
      // ignore JSON parse errors on error body
    }
    throw new Error(errorDetail);
  }

  return response.json();
};

export async function fetchApplications(
  limit = 50,
): Promise<ApplicationSummary[]> {
  const res = await fetch(`${API_BASE}/applications?limit=${limit}`);
  if (!res.ok) {
    throw new Error(`Failed to fetch applications (${res.status})`);
  }
  const body = await res.json();
  return body.applications || [];
}

export async function fetchApplicationDetail(
  applicationId: number,
): Promise<ApplicationDetailResponse> {
  const res = await fetch(`${API_BASE}/applications/${applicationId}`);
  if (!res.ok) {
    throw new Error(`Failed to load application #${applicationId}`);
  }
  return res.json();
}

export async function submitDecisionOverride(
  applicationId: number,
  payload: {
    reviewer: string;
    override_decision: string;
    override_reason: string;
  },
): Promise<{
  application_id: number;
  decision_id: number;
  original_decision: string;
  override_decision: string;
  reviewer: string;
  override_reason: string;
  reviewed_at: string;
}> {
  const res = await fetch(
    `${API_BASE}/applications/${applicationId}/override`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
  );
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      msg = extractErrorMessage(body, res.status);
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return res.json();
}
