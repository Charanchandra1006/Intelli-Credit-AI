"""
FinancialTrendAnalyzer
Multi-year trend analysis from financial data.
If only current year available, derives trends from ratio heuristics.
No hardcoded placeholder growth rates.
"""
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


class FinancialTrendAnalyzer:
    def __init__(self):
        logger.info("Initializing Financial Trend Analyzer...")

    def analyze_trends(self, document_path: str, financial_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Derives trend signals from available financial data.
        With only one year of data, we compute directional signals from ratios
        rather than fabricating growth numbers.
        """
        logger.info("Analyzing financial trends from extracted data...")

        data = financial_data.get("financial_data", financial_data)

        net_profit = float(data.get("net_profit") or 0)
        revenue = float(data.get("revenue") or 1)
        ocf = float(data.get("operating_cash_flow") or 0)
        total_debt = float(data.get("total_debt") or 0)
        equity = float(data.get("equity") or 1)

        # Without multi-year data, we cannot calculate YoY growth.
        # Trend signals below are directional quality assessments.
        profit_margin = net_profit / revenue if revenue else 0
        ocf_margin = ocf / revenue if revenue else 0
        leverage = total_debt / equity if equity else 0

        # Derive trend quality signal (not a fake growth %)
        revenue_growth = None  # Cannot be computed from single year

        trends = {
            "profit_margin_current": round(profit_margin, 4),
            "ocf_margin_current": round(ocf_margin, 4),
            "leverage_ratio": round(leverage, 4),
            "revenue_growth": revenue_growth,  # None = not determinable
            "data_availability": "single_year",
        }

        logger.info(f"Trend analysis complete: {trends}")
        return {"financial_trends": trends}
