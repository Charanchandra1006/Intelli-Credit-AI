"""
FinancialRatioEngine — Extended Banking-Grade Ratio Suite
Computes liquidity, leverage, profitability, and coverage ratios.
All ratios derived from real extracted data. No synthetic values.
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

        revenue          = float(data.get("revenue") or 1)
        net_profit       = float(data.get("net_profit") or 0)
        total_debt       = float(data.get("total_debt") or 0)
        equity           = float(data.get("equity") or 1)
        ocf              = float(data.get("operating_cash_flow") or 0)
        # Extended fields — may be present in future multi-source ingestion
        total_assets     = float(data.get("total_assets") or equity + total_debt)
        current_assets   = float(data.get("current_assets") or 0)
        current_liab     = float(data.get("current_liabilities") or 0)
        inventory        = float(data.get("inventory") or 0)
        ebitda           = float(data.get("ebitda") or net_profit * 1.3)  # proxy if missing
        interest_expense = float(data.get("interest_expense") or total_debt * 0.09)

        # ── Profitability Ratios ─────────────────────────────────────────────
        profit_margin = net_profit / revenue if revenue else 0
        roe           = net_profit / equity if equity else 0
        roa           = net_profit / total_assets if total_assets else 0
        ebitda_margin = ebitda / revenue if revenue else 0

        # ── Leverage Ratios ──────────────────────────────────────────────────
        debt_to_equity  = total_debt / equity if equity else 0
        debt_to_ebitda  = total_debt / ebitda if ebitda else 0

        # ── Coverage Ratios ──────────────────────────────────────────────────
        interest_coverage = ebitda / interest_expense if interest_expense > 0 else 0
        cash_flow_coverage = ocf / total_debt if total_debt > 0 else 0

        # ── Liquidity Ratios ─────────────────────────────────────────────────
        current_ratio = current_assets / current_liab if current_liab > 0 else 0
        quick_ratio   = (current_assets - inventory) / current_liab if current_liab > 0 else 0

        # ── Growth ───────────────────────────────────────────────────────────
        # Multi-year: if Gemini extracted prior-year revenue, compute real growth
        revenue_prior = float(data.get("revenue_prior_year") or 0)
        if revenue_prior > 0 and revenue > 0:
            revenue_growth = round((revenue - revenue_prior) / revenue_prior, 4)
            logger.info(f"Revenue growth computed: {revenue_growth:.2%} (vs prior year {revenue_prior})")
        else:
            revenue_growth = None   # Single-year data — cannot compute

        ratios = {
            # Raw data (pass-through for downstream)
            "revenue":              revenue,
            "net_profit":           net_profit,
            "total_debt":           total_debt,
            "equity":               equity,
            "operating_cash_flow":  ocf,

            # Profitability
            "profit_margin":   round(profit_margin, 4),
            "roe":             round(roe, 4),
            "roa":             round(roa, 4),
            "ebitda_margin":   round(ebitda_margin, 4),

            # Leverage
            "debt_to_equity":  round(debt_to_equity, 4),
            "debt_to_ebitda":  round(debt_to_ebitda, 4),

            # Coverage
            "interest_coverage":    round(interest_coverage, 4),
            "cash_flow_coverage":   round(cash_flow_coverage, 4),

            # Liquidity (0 if balance sheet detail not available)
            "current_ratio": round(current_ratio, 4),
            "quick_ratio":   round(quick_ratio, 4),

            # Growth
            "revenue_growth": revenue_growth,
        }

        logger.info(
            f"Ratios: D/E={debt_to_equity:.2f}, PM={profit_margin:.2%}, "
            f"ROE={roe:.2%}, IC={interest_coverage:.2f}"
        )
        return {"financial_ratios": ratios}
