export type FinancialData = {
  revenue?: number;
  profit?: number;
  total_debt?: number;
  assets?: number;
  liabilities?: number;
  [key: string]: any;
};

export type FinancialSentiment = {
  positive: number;
  negative: number;
  neutral: number;
};

export type ResearchResults = {
  negative_news: number;
  litigation_cases: number;
  sector_outlook: string;
  retrieved_news: string[];
  aggregate_legal_risk_score: number;
  active_litigation_detected: boolean;
};

export type CreditAnalysisResult = {
  financial_data: FinancialData;
  financial_sentiment: FinancialSentiment;
  research_results: ResearchResults;
  legal_risk_score: number;
  risk_score: number;
  default_probability: number;
  fraud_risk: string;
  top_risk_factors: string[];
  cam_report: string;
};
