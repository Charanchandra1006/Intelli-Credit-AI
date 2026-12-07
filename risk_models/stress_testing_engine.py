"""Real scenario-based Stress Testing Engine computed from extracted EBITDA and debt."""
import math
from typing import Dict, Any, Optional


def _classify_dscr(dscr: float) -> str:
    if dscr >= 1.5:
        return "LOW"
    if dscr >= 1.1:
        return "MODERATE"
    return "HIGH"


def _annual_debt_service(principal: float, annual_rate_pct: float, tenure_months: float = 60.0) -> float:
    if principal <= 0:
        return 0.0
    r = (annual_rate_pct / 100.0) / 12.0
    n = max(tenure_months, 1.0)
    if r <= 0:
        return (principal / n) * 12.0
    emi = principal * r * math.pow(1 + r, n) / (math.pow(1 + r, n) - 1)
    return emi * 12.0


class StressTestingEngine:
    def simulate(
        self,
        financial_data: Dict[str, Any],
        affordability: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Simulate stressed DSCR under revenue/EBITDA and interest-rate shocks."""
        data = financial_data.get("financial_data", financial_data) or {}
        ebitda = float(data.get("ebitda") or 0)
        net_profit = float(data.get("net_profit") or 0)
        if ebitda <= 0 and net_profit > 0:
            ebitda = net_profit * 1.3

        total_debt = float(data.get("total_debt") or 0)
        interest_exp = float(data.get("interest_expense") or 0)

        if affordability and float(affordability.get("annual_debt_service") or 0) > 0:
            new_loan_ads = float(affordability["annual_debt_service"])
            existing_interest = interest_exp if interest_exp > 0 else (total_debt * 0.09 if total_debt > 0 else 0.0)
            base_ads = new_loan_ads + existing_interest
            loan_principal = float(affordability.get("debt_after_loan") or total_debt)
        elif total_debt > 0:
            # Approximate existing annual debt service (interest + 5-yr principal amortization)
            base_rate = (interest_exp / total_debt * 100.0) if interest_exp > 0 else 10.0
            base_rate = min(max(base_rate, 6.0), 20.0)
            base_ads = _annual_debt_service(total_debt, base_rate, 60.0)
            loan_principal = total_debt
        else:
            return {
                "available": False,
                "reason": "No debt or loan service obligation to stress-test",
            }

        if ebitda <= 0:
            return {
                "available": True,
                "scenario_revenue_drop_20pct": {"dscr": 0.0, "risk": "HIGH"},
                "scenario_interest_rate_up_200bps": {"dscr": 0.0, "risk": "HIGH"},
                "scenario_sector_downturn": {"dscr": 0.0, "risk": "HIGH"},
            }

        dscr_rev_drop = round((ebitda * 0.80) / base_ads, 2)
        ads_rate_shock = base_ads + (loan_principal * 0.02)
        dscr_rate_up = round(ebitda / ads_rate_shock, 2)
        ads_downturn = base_ads + (loan_principal * 0.015)
        dscr_downturn = round((ebitda * 0.75) / ads_downturn, 2)

        return {
            "available": True,
            "scenario_revenue_drop_20pct": {
                "dscr": dscr_rev_drop,
                "risk": _classify_dscr(dscr_rev_drop),
            },
            "scenario_interest_rate_up_200bps": {
                "dscr": dscr_rate_up,
                "risk": _classify_dscr(dscr_rate_up),
            },
            "scenario_sector_downturn": {
                "dscr": dscr_downturn,
                "risk": _classify_dscr(dscr_downturn),
            },
        }
