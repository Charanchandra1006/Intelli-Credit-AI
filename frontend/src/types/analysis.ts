export type FinancialData = {
  revenue?: number;
  net_profit?: number;
  total_debt?: number;
  equity?: number;
  operating_cash_flow?: number;
  [key: string]: any;
};

export type FinancialRatios = {
  debt_to_equity?: number;
  profit_margin?: number;
  roe?: number;
  interest_coverage?: number;
  cash_flow_coverage?: number;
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
  financial_ratios?: FinancialRatios;
  financial_sentiment: FinancialSentiment;
  research_results: ResearchResults;
  legal_risk_score: number;
  risk_score: number;
  default_probability: number;
  fraud_risk: string;
  fraud_flags?: string[];
  top_risk_factors: string[];
  cam_report: string;
  credit_rating: string;
  loan_recommendation?: string;
};
