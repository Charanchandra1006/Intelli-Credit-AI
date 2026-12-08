export type FinancialData = {
  revenue?: number;
  net_profit?: number;
  ebitda?: number;
  total_debt?: number;
  equity?: number;
  net_worth?: number;
  operating_cash_flow?: number;
  [key: string]: any;
};

export type FinancialRatios = {
  debt_to_equity?: number;
  profit_margin?: number;
  roe?: number;
  roa?: number;
  ebitda_margin?: number;
  interest_coverage?: number;
  cash_flow_coverage?: number;
  debt_to_ebitda?: number;
  current_ratio?: number;
  quick_ratio?: number;
  revenue_growth?: number | null;
  [key: string]: any;
};

export type FinancialSentiment = {
  positive: number;
  negative: number;
  neutral: number;
};

export type ResearchResults = {
  research_available?: boolean;
  negative_news: number;
  litigation_cases: number;
  sector_outlook: string;
  retrieved_news: string[];
  news_articles?: {
    title: string;
    url: string;
    published_date?: string;
    snippet: string;
    forum?: string | null;
    category?: string;
    severity?: string;
    entity_type?: string;
    entity_name?: string;
  }[];
  tribunal_and_regulatory_hits?: any[];
  rating_agency_mentions?: any[];
  director_screening?: {
    screened_count?: number;
    screened_directors?: string[];
    flagged_directors?: string[];
    clean_directors?: string[];
    director_findings?: any[];
  };
  aggregate_legal_risk_score: number | null;
  active_litigation_detected: boolean;
};

export type ReconciliationItem = {
  field: string;
  caf_value: number;
  pdf_value: number;
  difference_pct: string;
  status: "OK" | "WARNING" | "FLAG" | "UNAVAILABLE";
};

export type Reconciliation = {
  items: ReconciliationItem[];
  fraud_flags: string[];
  fraud_level: "LOW" | "MEDIUM" | "HIGH";
};

export type Affordability = {
  emi: number;
  annual_debt_service: number;
  dscr: number;
  dscr_status: "SAFE" | "MODERATE" | "RISKY" | "REJECT";
  ltv: number;
  ltv_status: "SAFE" | "MODERATE" | "HIGH RISK" | "UNSECURED";
  debt_after_loan: number;
  debt_to_ebitda: number;
};

export type CreditDecision = {
  fraud_flag: "LOW" | "MEDIUM" | "HIGH";
  dscr: number;
  dscr_status: string;
  ltv: number;
  ltv_status: string;
  debt_to_ebitda: number;
  credit_decision: "APPROVE" | "CONDITIONAL APPROVAL" | "REJECT";
  decision_rationale: string;
};

export type CompanyProfile = {
  company_name: string;
  cin?: string | null;
  pan?: string | null;
  gstin?: string | null;
  industry: string;
  headquarters: string;
  year_of_incorporation: number | null;
};

export type EntityResolution = {
  legal_name: string;
  cin?: string | null;
  pan?: string | null;
  gstin?: string | null;
  registered_office?: string | null;
  industry?: string | null;
  year_of_incorporation?: number | null;
  directors?: { name: string; din?: string | null; designation?: string }[];
  promoters?: { name: string; type?: string; din_or_cin?: string | null }[];
  subsidiaries?: { name: string; cin?: string | null; relationship?: string }[];
  auditors?: { name: string; firm_reg_no?: string | null }[];
  resolution_confidence?: number;
  search_anchor?: string;
};

export type CAFData = {
  declared_revenue: number;
  declared_debt: number;
  requested_loan_amount: number;
  tenure_months: number;
  interest_rate_percent: number;
  collateral_value: number;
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
  final_credit_decision?: string;
  request_id?: string;
  application_id?: number;
  company_id?: number;
  decision_id?: number;
  human_review?: {
    reviewer?: string | null;
    override_decision?: string | null;
    override_reason?: string | null;
    reviewed_at?: string | null;
  };
  // CAF-enhanced & Entity Resolution fields
  caf_data?: CAFData;
  entity_resolution?: EntityResolution;
  company_profile?: CompanyProfile;
  segments?: string[];
  management?: { name: string; din?: string | null; designation: string }[];
  caf_risk_flags?: string[];
  reconciliation?: Reconciliation;
  affordability?: Affordability;
  decision?: CreditDecision;
  
  // Enterprise Modules Out
  gst_analysis?: any;
  bank_statement_analysis?: any;
  due_diligence_insights?: any;
  mca_filings?: {
    available?: boolean;
    status?: string;
    cin_decoded?: {
      cin: string;
      listing_status: string;
      nic_code: string;
      roc_state: string;
      incorporation_year: number;
      company_category: string;
      roc_registration_no: string;
    } | null;
    auditor_opinion?: string | null;
    going_concern_uncertainty?: boolean;
    caro_default_reported?: boolean;
    registered_charges_disclosed?: boolean;
    contingent_liabilities_mentioned?: number;
    governance_flags?: string[];
    public_registry_sources?: {
      registry: string;
      title: string;
      url: string;
      published_date?: string;
      snippet: string;
    }[];
  };
  litigation_intelligence?: {
    available?: boolean;
    litigation_cases?: number;
    pdf_disclosures?: number;
    litigation_risk?: string;
    company_cases?: any[];
    regulatory_actions?: any[];
    director_cases?: any[];
    pdf_disclosure_excerpts?: any[];
  };
  shareholding_pattern?: any;
  circular_trading?: any;
  early_warning_signals?: string[];
  triangulation?: {
    available?: boolean;
    sources_compared?: string[];
    checks?: {
      check: string;
      source_a: string;
      value_a: number | string;
      source_b: string;
      value_b: number | string;
      variance_pct?: number | null;
      status: "OK" | "WARNING" | "FLAG";
      note: string;
    }[];
    flags?: string[];
    triangulation_score?: number;
    overall_integrity?: "VERIFIED" | "WARNING" | "MISMATCH";
  };
  stress_testing?: any;
  corporate_network?: any;
  monitoring_alert?: any;
};

export type ApplicationSummary = {
  application_id: number;
  request_id: string;
  company_id: number;
  company_name: string;
  mode: string;
  status: string;
  created_at: string | null;
  score: number | null;
  rating: string | null;
  decision: string | null;
  raw_decision: string | null;
  reviewer: string | null;
  override_decision: string | null;
};

export type ApplicationDetailResponse = {
  application_id: number;
  request_id: string;
  mode: string;
  status: string;
  created_at: string | null;
  company?: CompanyProfile & { id: number };
  findings?: any[];
  decision?: {
    id: number;
    score: number;
    rating: string;
    default_probability: number;
    fraud_risk: string;
    decision: string;
    reasons: string[];
    reviewer?: string | null;
    override_decision?: string | null;
    override_reason?: string | null;
    reviewed_at?: string | null;
  };
  result?: CreditAnalysisResult | null;
};
