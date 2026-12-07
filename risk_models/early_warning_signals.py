"""Real deterministic Early Warning Signal detection from extracted financials and intelligence."""
from typing import Dict, Any, List


class EarlyWarningEngine:
    def detect_signals(self, financial_data: Dict[str, Any], updates: Dict[str, Any]) -> List[str]:
        """Evaluate real early warning triggers from extracted financials, ratios, and intelligence."""
        signals: List[str] = []
        data = financial_data.get("financial_data", financial_data) or {}
        ratios = updates.get("ratios") or {}
        recon = updates.get("reconciliation") or {}
        intel = updates.get("external_intelligence") or {}
        shareholding = updates.get("shareholding") or {}
        trends = updates.get("trends") or {}

        revenue = float(data.get("revenue") or 0)
        net_profit = float(data.get("net_profit") or 0)
        ocf = float(data.get("operating_cash_flow") or 0)
        d2e = float(ratios.get("debt_to_equity") or 0)
        ic = float(ratios.get("interest_coverage") or 0)
        pm = float(ratios.get("profit_margin") or 0)

        if revenue > 0 and net_profit < 0:
            signals.append(f"Net loss reported (profit margin {pm:.1%}) — profitability stress")
        elif 0 < pm < 0.03:
            signals.append(f"Thin profit margin ({pm:.1%}) — vulnerable to cost shocks")

        if net_profit > 0 and ocf < 0:
            signals.append("Negative operating cash flow despite positive net profit")

        if d2e > 2.5:
            signals.append(f"Elevated leverage (Debt/Equity = {d2e:.2f}x)")

        if 0 < ic < 1.5:
            signals.append(f"Tight interest coverage ({ic:.2f}x < 1.5x)")

        rev_growth = trends.get("revenue_growth")
        if rev_growth is not None and rev_growth < -0.10:
            signals.append(f"Revenue contracted {rev_growth:.1%} YoY")

        pledged = shareholding.get("pledged_shares_pct")
        if pledged is not None and pledged > 25.0:
            signals.append(f"Elevated promoter share pledge ({pledged:.1f}%)")

        litigation = int(intel.get("litigation_cases") or 0)
        if litigation > 0:
            signals.append(f"Active litigation/regulatory mentions detected ({litigation})")

        if recon.get("fraud_level") == "HIGH":
            signals.append("Material variance between CAF declarations and audited financials")

        return signals
