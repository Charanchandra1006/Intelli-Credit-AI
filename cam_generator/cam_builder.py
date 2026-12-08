"""
CAMBuilder — Step 9
Generates a bank-grade Credit Appraisal Memo via Gemini.
Plain-text professional output — no markdown, no AI jargon.
3-retry with backoff. Falls back to a structured local memo if Gemini is unavailable.
"""
import os
import time
import logging
import datetime
from typing import Dict, Any

logger = logging.getLogger(__name__)


def _fmt_crore(value) -> str:
    """Convert raw number to human-readable Indian currency string."""
    try:
        v = float(value or 0)
        if v == 0:
            return "Nil"
        crore = abs(v) / 10_000_000
        if crore >= 1:
            prefix = "-" if v < 0 else ""
            return f"{prefix}Rs.{crore:,.2f} Crore"
        lakh = abs(v) / 100_000
        prefix = "-" if v < 0 else ""
        return f"{prefix}Rs.{lakh:,.2f} Lakh"
    except Exception:
        return str(value)


def _fmt_pct(value) -> str:
    if value is None:
        return "N/A"
    try:
        return f"{float(value) * 100:.2f}%"
    except Exception:
        return "N/A"


def _fmt_ratio(value) -> str:
    if value is None:
        return "N/A"
    try:
        return f"{float(value):.2f}x"
    except Exception:
        return "N/A"


def _interpret_de(val) -> str:
    if val is None:
        return "Unavailable"
    v = float(val)
    if v == 0:
        return "Debt-free"
    if v <= 1.0:
        return "Conservative leverage"
    if v <= 2.5:
        return "Moderate leverage"
    return "Elevated leverage"


def _interpret_margin(val) -> str:
    if val is None:
        return "Unavailable"
    v = float(val)
    if v < 0:
        return "Operating loss"
    if v < 0.05:
        return "Thin margin"
    if v <= 0.15:
        return "Healthy margin"
    return "Strong profitability"


def _interpret_ic(val) -> str:
    if val is None:
        return "Interest expense not reported"
    v = float(val)
    if v < 1.5:
        return "Tight debt servicing"
    if v < 3.0:
        return "Adequate coverage"
    return "Strong debt servicing"


def _build_local_cam(company: str, fd: dict, ratios: dict,
                     risk: dict, fraud: dict, intel: dict,
                     factors: list, recommendation: str,
                     entity_res: dict = None, mca: dict = None, lit_intel: dict = None,
                     triangulation: dict = None) -> str:
    """
    Builds a structured local CAM when Gemini is unavailable.
    Plain text, bank-style format.
    """
    today = datetime.date.today().strftime("%d %B %Y")
    rs = risk.get("risk_score", "N/A")
    rating = risk.get("credit_rating", "N/A")
    dp = f"{float(risk.get('default_probability', 0)) * 100:.1f}%"

    bullets = "\n".join([f"  - {f}" for f in factors]) if factors else "  - No material risk factors identified"
    er = entity_res or {}
    mca_d = mca or {}
    lit_d = lit_intel or {}
    cin = er.get("cin") or "Not disclosed"
    auditor_op = mca_d.get("auditor_opinion") or "Not verified"
    dir_screen = lit_d.get("director_screening") or {}
    citations = []
    for c in (lit_d.get("company_cases") or []) + (lit_d.get("regulatory_actions") or []) + (lit_d.get("director_cases") or []):
        if c.get("url"):
            citations.append(f"  - [{c.get('forum', 'Source')}] {c.get('title', 'Finding')} ({c.get('url')})")
    citation_block = "\n".join(citations[:6]) if citations else "  - No external adverse citations recorded"
    tri_d = triangulation or {}
    tri_summary = (
        f"{tri_d.get('overall_integrity', 'N/A')} (Score: {tri_d.get('triangulation_score', 'N/A')}/100, "
        f"Sources: {', '.join(tri_d.get('sources_compared') or ['PDF'])})"
        if tri_d.get("available") else "Not available"
    )

    return f"""CREDIT APPRAISAL MEMORANDUM
CONFIDENTIAL - FOR CREDIT COMMITTEE USE ONLY

Date: {today}
Borrower: {company.upper()}
Prepared by: Intelli-Credit AI Risk Engine

========================================
1. BORROWER OVERVIEW
========================================
Company: {company.upper()}
CIN: {cin} | Auditor Opinion: {auditor_op} | Directors Screened: {dir_screen.get('screened_count', 0)}
Analysis Date: {today}
Report Type: Corporate Credit Appraisal

========================================
2. FINANCIAL PERFORMANCE
========================================

Metric                  | Extracted Period
------------------------|-------------------
------------------------|-------------------
Revenue                 | {_fmt_crore(fd.get('revenue'))}
Net Profit              | {_fmt_crore(fd.get('net_profit'))}
Total Debt              | {_fmt_crore(fd.get('total_debt'))}
Equity                  | {_fmt_crore(fd.get('equity'))}
Operating Cash Flow     | {_fmt_crore(fd.get('operating_cash_flow'))}

========================================
3. KEY FINANCIAL RATIOS
========================================

Ratio                   | Value                  | Interpretation
------------------------|------------------------|------------------------------
Debt to Equity          | {_fmt_ratio(ratios.get('debt_to_equity'))}                | {_interpret_de(ratios.get('debt_to_equity'))}
Profit Margin           | {_fmt_pct(ratios.get('profit_margin'))}               | {_interpret_margin(ratios.get('profit_margin'))}
Return on Equity        | {_fmt_pct(ratios.get('roe'))}               | Capital efficiency
Interest Coverage       | {_fmt_ratio(ratios.get('interest_coverage'))}                | {_interpret_ic(ratios.get('interest_coverage'))}
Cash Flow Coverage      | {_fmt_ratio(ratios.get('cash_flow_coverage'))}                | Operating cash sustainability

========================================
4. CREDIT RISK ASSESSMENT
========================================

Risk Score:             {rs} / 100
Credit Rating:          {rating}
Default Probability:    {dp}
Fraud Risk:             {str(fraud.get('fraud_risk', 'Low')).title()}
Fraud Anomaly Flags:    {'; '.join(fraud.get('fraud_flags', [])) or 'None detected'}
Triangulation Check:    {tri_summary}

Sector Risk Level:      {str(intel.get('sector_risk', 'Unknown')).title()}
Active Litigation:      {intel.get('litigation_cases', 0)} case(s)
Negative News:          {intel.get('negative_news_count', 0)} mention(s)
Legal & Registry Citations:
{citation_block}

========================================
5. KEY RISK DRIVERS
========================================

{bullets}

========================================
6. FINAL LENDING RECOMMENDATION
========================================

{recommendation}
"""


class CAMBuilder:
    def __init__(self):
        logger.info("Initializing CAM Builder (Gemini 2.5 Flash)...")
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.client = None
        if self.api_key:
            try:
                from google import genai
                from google.genai import types
                self.client = genai.Client(
                    api_key=self.api_key,
                    http_options=types.HttpOptions(timeout=60_000),
                )
                logger.info("Gemini client ready for CAM generation (60s HTTP timeout).")
            except Exception as e:
                logger.warning(f"Gemini client init failed: {e}. Will use local CAM fallback.")
        else:
            logger.warning("GEMINI_API_KEY not set. Will use local CAM fallback.")

    def generate_cam(self,
                     company_name: str,
                     financial_data: Dict[str, Any],
                     financial_ratios: Dict[str, Any],
                     financial_trends: Dict[str, Any],
                     external_intelligence: Dict[str, Any],
                     corporate_graph: Dict[str, Any],
                     risk_prediction: Dict[str, Any],
                     fraud_risk: Dict[str, Any],
                     explanation: Dict[str, Any],
                     loan_recommendation: str,
                     entity_resolution: Dict[str, Any] = None,
                     mca_filings: Dict[str, Any] = None,
                     litigation_intelligence: Dict[str, Any] = None,
                     triangulation: Dict[str, Any] = None) -> Dict[str, str]:

        fd = financial_data.get("financial_data", financial_data)
        ratios = financial_ratios.get("financial_ratios", financial_ratios)

        # Pre-format all values
        rev   = _fmt_crore(fd.get("revenue"))
        prof  = _fmt_crore(fd.get("net_profit"))
        debt  = _fmt_crore(fd.get("total_debt"))
        eq    = _fmt_crore(fd.get("equity"))
        ocf   = _fmt_crore(fd.get("operating_cash_flow"))
        de    = _fmt_ratio(ratios.get("debt_to_equity"))
        pm    = _fmt_pct(ratios.get("profit_margin"))
        roe   = _fmt_pct(ratios.get("roe"))
        ic    = _fmt_ratio(ratios.get("interest_coverage"))
        cfc   = _fmt_ratio(ratios.get("cash_flow_coverage"))

        rs    = risk_prediction.get("risk_score", "N/A")
        rtg   = risk_prediction.get("credit_rating", "N/A")
        dp    = f"{float(risk_prediction.get('default_probability', 0)) * 100:.1f}%"

        sector = str(external_intelligence.get("sector_risk", "Moderate")).title()
        lit    = external_intelligence.get("litigation_cases", 0)
        neg    = external_intelligence.get("negative_news_count", 0)
        fraud  = str(fraud_risk.get("fraud_risk", "Low")).title()
        flags  = "; ".join(fraud_risk.get("fraud_flags", [])) or "None detected"

        factors = explanation.get("top_risk_factors", [])
        risk_bullets = "\n".join([f"  - {f}" for f in factors]) or "  - No material risk factors identified"

        er = entity_resolution or {}
        mca_d = mca_filings or {}
        lit_d = litigation_intelligence or {}
        dir_screen = lit_d.get("director_screening") or {}
        legal_citations = []
        for c in (lit_d.get("company_cases") or []) + (lit_d.get("regulatory_actions") or []) + (lit_d.get("director_cases") or []):
            if c.get("url"):
                legal_citations.append(f"  - [{c.get('forum', 'Source')} | {c.get('severity', 'MEDIUM')}] {c.get('title', 'Record')} ({c.get('url')})")
        for a in (external_intelligence.get("news_articles") or [])[:4]:
            if a.get("url") and not any(a["url"] in x for x in legal_citations):
                legal_citations.append(f"  - [{a.get('category', 'news')}] {a.get('title', 'Article')} ({a['url']})")
        citations_str = "\n".join(legal_citations[:8]) or "  - No external source links retrieved"

        tri_d = triangulation or {}
        tri_line = (
            f"  Triangulation Integrity: {tri_d.get('overall_integrity', 'N/A')} ({tri_d.get('triangulation_score', 'N/A')}/100) across {', '.join(tri_d.get('sources_compared') or ['PDF'])}"
            if tri_d.get("available") else "  Triangulation Integrity: PDF only"
        )
        today = datetime.date.today().strftime("%d %B %Y")

        # Compact, focused prompt — avoids token limit disconnects
        prompt = f"""You are a Senior Corporate Credit Risk Analyst writing a formal Credit Appraisal Memorandum.

STRICT RULES:
- Write in plain professional text only. No markdown (no **, no ##, no *).
- Do not mention "AI", "machine learning", "SHAP", or any technical model terms.
- Use short paragraphs (2-4 sentences max).
- Use pipe tables for financial data.
- Reference specific numbers provided below. Do not invent data.

COMPANY: {company_name.upper()} (CIN: {er.get('cin') or 'N/A'} | PAN: {er.get('pan') or 'N/A'})
DATE: {today}

STATUTORY & DIRECTOR SCREENING:
  Auditor Opinion: {mca_d.get('auditor_opinion') or 'N/A'} | Going Concern Issue: {mca_d.get('going_concern_uncertainty', False)} | CARO Default: {mca_d.get('caro_default_reported', False)}
  Directors Screened: {dir_screen.get('screened_count', 0)} | Flagged Directors: {', '.join(dir_screen.get('flagged_directors') or []) or 'None'}
{tri_line}

VERIFIED CITATIONS & SOURCES (cite URLs in Section 6 if relevant):
{citations_str}

FINANCIAL DATA (use exactly as shown):
  Revenue: {rev} | Net Profit: {prof} | Debt: {debt} | Equity: {eq} | OCF: {ocf}

RATIOS:
  D/E: {de} | Profit Margin: {pm} | ROE: {roe} | Interest Coverage: {ic} | CF Coverage: {cfc}

RISK:
  Score: {rs}/100 | Rating: {rtg} | Default Prob: {dp} | Fraud Risk: {fraud}
  Fraud Flags: {flags} | Sector Risk: {sector} | Litigation: {lit} | Neg. News: {neg}

KEY RISK DRIVERS:
{risk_bullets}

RECOMMENDATION: {loan_recommendation}

Write the CAM with these 9 sections in UPPERCASE PLAIN TEXT headings:
1. BORROWER OVERVIEW
2. BUSINESS PROFILE
3. FINANCIAL PERFORMANCE (include pipe table with the financial data above)
4. KEY FINANCIAL RATIOS (include pipe table with ratio values and brief interpretation)
5. INDUSTRY OUTLOOK
6. LEGAL AND REPUTATIONAL RISK
7. CREDIT RISK ASSESSMENT (state: Score {rs}/100, Rating {rtg}, Default Prob {dp})
8. KEY RISK DRIVERS (use dash bullets)
9. FINAL LENDING RECOMMENDATION (clear APPROVE/CONDITIONAL APPROVE/REJECT + 2-3 sentence rationale)
"""

        GEMINI_MODELS = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-flash-latest"]

        if self.client:
            for model_name in GEMINI_MODELS:
                try:
                    logger.info(f"CAM generation using model: {model_name}")
                    from google.genai import types
                    response = self.client.models.generate_content(
                        model=model_name,
                        contents=prompt,
                        config=types.GenerateContentConfig(temperature=0.2),
                    )
                    cam_text = response.text.strip()
                    logger.info(f"CAM generated successfully via {model_name}.")
                    return {"cam_report": cam_text}

                except Exception as e:
                    err_str = str(e)
                    if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                        logger.warning(f"CAM: {model_name} quota exhausted → trying next model")
                        time.sleep(3)
                        continue
                    logger.warning(f"CAM: {model_name} failed: {e}")
                    break   # Non-429 error — jump to local fallback

            logger.warning("All Gemini models failed for CAM. Using local structured fallback.")


        # Fallback: build a clean structured memo locally without Gemini
        local_cam = _build_local_cam(
            company=company_name,
            fd=fd,
            ratios=ratios,
            risk=risk_prediction,
            fraud=fraud_risk,
            intel=external_intelligence,
            factors=factors,
            recommendation=loan_recommendation,
            entity_res=entity_resolution,
            mca=mca_filings,
            lit_intel=litigation_intelligence,
            triangulation=triangulation,
        )
        logger.info("Local structured CAM generated as fallback.")
        return {"cam_report": local_cam}
