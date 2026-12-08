"""
FinancialRatioEngine — Extended Banking-Grade Ratio Suite
Computes liquidity, leverage, profitability, and coverage ratios.
All ratios derived strictly from extracted data; unavailable ratios return None.
"""
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


class FinancialRatioEngine:
    def __init__(self):
        logger.info("Initializing Financial Ratio Engine (Extended)...")

    def compute_ratios(self, financial_data: Dict[str, Any]) -> Dict[str, Any]:
        logger.info("Computing financial ratios...")

        data = financial_data.get("financial_data", financial_data)

        revenue          = float(data.get("revenue") or 0)
        net_profit       = float(data.get("net_profit") or 0)
        total_debt       = float(data.get("total_debt") or 0)
        equity           = float(data.get("equity") or 0)
        ocf              = float(data.get("operating_cash_flow") or 0)
        total_assets     = float(data.get("total_assets") or (equity + total_debt if (equity or total_debt) else 0))
        current_assets   = float(data.get("current_assets") or 0)
        current_liab     = float(data.get("current_liabilities") or 0)
        inventory        = float(data.get("inventory") or 0)
        interest_expense = float(data.get("interest_expense") or 0)
        ebitda           = float(data.get("ebitda") or 0)
        if ebitda == 0:
            pbt = float(data.get("pbt") or 0)
            dep = float(data.get("depreciation") or 0)
            if pbt != 0 or dep != 0:
                ebitda = pbt + interest_expense + dep

        # ── Profitability Ratios ─────────────────────────────────────────────
        profit_margin = round(net_profit / revenue, 4) if revenue > 0 else 0.0
        roe           = round(net_profit / equity, 4) if equity != 0 else None
        roa           = round(net_profit / total_assets, 4) if total_assets > 0 else None
        ebitda_margin = round(ebitda / revenue, 4) if (revenue > 0 and ebitda != 0) else None

        # ── Leverage Ratios ──────────────────────────────────────────────────
        debt_to_equity = round(total_debt / equity, 4) if equity != 0 else None
        debt_to_ebitda = round(total_debt / ebitda, 4) if ebitda > 0 else None

        # ── Coverage Ratios (None when interest_expense / debt is absent) ────
        interest_coverage  = round(ebitda / interest_expense, 4) if (interest_expense > 0 and ebitda != 0) else None
        cash_flow_coverage = round(ocf / total_debt, 4) if total_debt > 0 else None

        # ── Liquidity Ratios ─────────────────────────────────────────────────
        current_ratio = round(current_assets / current_liab, 4) if (current_assets > 0 and current_liab > 0) else None
        quick_ratio   = round((current_assets - inventory) / current_liab, 4) if (current_assets > 0 and current_liab > 0) else None

        # ── Growth ───────────────────────────────────────────────────────────
        revenue_prior = float(data.get("revenue_prior_year") or 0)
        if revenue_prior > 0 and revenue > 0:
            revenue_growth = round((revenue - revenue_prior) / revenue_prior, 4)
            logger.info(f"Revenue growth computed: {revenue_growth:.2%} (vs prior year {revenue_prior})")
        else:
            revenue_growth = None

        ratios = {
            "revenue":              revenue,
            "net_profit":           net_profit,
            "total_debt":           total_debt,
            "equity":               equity,
            "operating_cash_flow":  ocf,
            "profit_margin":        profit_margin,
            "roe":                  roe,
            "roa":                  roa,
            "ebitda_margin":        ebitda_margin,
            "debt_to_equity":       debt_to_equity,
            "debt_to_ebitda":       debt_to_ebitda,
            "interest_coverage":    interest_coverage,
            "cash_flow_coverage":   cash_flow_coverage,
            "current_ratio":        current_ratio,
            "quick_ratio":          quick_ratio,
            "revenue_growth":       revenue_growth,
        }

        logger.info(
            f"Ratios: D/E={debt_to_equity}, PM={profit_margin:.2%}, "
            f"ROE={roe}, IC={interest_coverage}"
        )
        return {"financial_ratios": ratios}
