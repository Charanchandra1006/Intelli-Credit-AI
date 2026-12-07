"""GST Analyzer — requires GST return data; returns unavailable state when not provided."""
from typing import Any, Dict


class GSTAnalyzer:
    def analyze(self, gst_data: Any) -> Dict[str, Any]:
        if not gst_data:
            return {
                "available": False,
                "status": "not_provided",
                "gst_turnover": None,
                "financial_revenue": None,
                "variance_pct": None,
                "circular_trading_risk": None,
            }
        # Real reconciliation when structured GST payload is supplied
        gst_turnover = float(gst_data.get("gst_turnover") or 0)
        fin_rev = float(gst_data.get("financial_revenue") or 0)
        variance = abs(gst_turnover - fin_rev) / fin_rev * 100.0 if fin_rev > 0 else 0.0
        return {
            "available": True,
            "status": "analyzed",
            "gst_turnover": gst_turnover,
            "financial_revenue": fin_rev,
            "variance_pct": round(variance, 2),
            "circular_trading_risk": "HIGH" if variance > 15 else "MODERATE" if variance > 5 else "LOW",
        }
