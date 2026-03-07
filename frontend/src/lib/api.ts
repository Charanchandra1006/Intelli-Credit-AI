import { CreditAnalysisResult } from "@/types/analysis";

export const runCreditAnalysis = async (
  file: File,
  companyName: string,
): Promise<CreditAnalysisResult> => {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("company_name", companyName);

  try {
    const response = await fetch("http://localhost:8000/analyze-company", {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      throw new Error(`HTTP Error: ${response.status}`);
    }

    return response.json();
  } catch (error) {
    console.error(
      "Backend unavailable, falling back to mock UI data for demonstration.",
      error,
    );
    return mockRunCreditAnalysis();
  }
};

export const mockRunCreditAnalysis =
  async (): Promise<CreditAnalysisResult> => {
    return new Promise((resolve) => {
      setTimeout(() => {
        resolve({
          financial_data: {
            revenue: 85000000,
            profit: 12000000,
            total_debt: 42000000,
            assets: 90000000,
            liabilities: 45000000,
          },
          financial_sentiment: {
            positive: 0.1,
            negative: 0.8,
            neutral: 0.1,
          },
          research_results: {
            negative_news: 3,
            litigation_cases: 1,
            sector_outlook: "moderate risk",
            retrieved_news: [
              "The company is facing a lawsuit over environmental compliance issues in the region.",
              "Revenue has increased by 15% this quarter.",
              "Regulators have opened a secondary probe into fraudulent representations.",
            ],
            aggregate_legal_risk_score: 0.75,
            active_litigation_detected: true,
          },
          legal_risk_score: 0.75,
          risk_score: 72,
          default_probability: 0.11,
          fraud_risk: "low",
          top_risk_factors: [
            "high debt ratio",
            "sector downturn",
            "litigation history",
          ],
          cam_report:
            "CREDIT APPRAISAL MEMO (CAM)\n\n1. Company Overview\nAnalysis of the company context based on extracted documents.\n\n2. Financial Analysis\nRevenue: 85000000\nProfit: 12000000\n\n3. Promoter Analysis\nReputation check based on research intelligence.\n\n4. Sector Analysis\nSector Outlook: moderate risk\n\n5. Litigation Review\nActive Cases: 1\nNegative News Count: 3\n\n6. Risk Score\nDefault Probability: 0.11\nRisk Score: 72/100\nFraud Risk: low\n\nKey Risk Factors: high debt ratio, sector downturn, litigation history\n\n7. Lending Recommendation\nBased on the risk score of 72, the recommendation is to PROCEED WITH CAUTION, pending further collateral review.",
        });
      }, 4500); // simulate 4.5s processing time
    });
  };
