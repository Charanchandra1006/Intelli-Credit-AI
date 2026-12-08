"""GST Analyzer — reconciles declared GST turnover against audited PDF revenue."""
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
                "direction": None,
                "circular_trading_risk": None,
            }

        gst_turnover = float(gst_data.get("gst_turnover") or 0)
        fin_rev = float(gst_data.get("financial_revenue") or 0)
        if fin_rev > 0:
            variance = abs(gst_turnover - fin_rev) / fin_rev * 100.0
            direction = (
                "gst_above_pdf"
                if gst_turnover > fin_rev * 1.05
                else ("gst_below_pdf" if gst_turnover < fin_rev * 0.95 else "aligned")
            )
        else:
            variance = 100.0 if gst_turnover > 0 else 0.0
            direction = "gst_without_pdf_revenue" if gst_turnover > 0 else "aligned"

        return {
            "available": True,
            "status": "analyzed",
            "gst_turnover": round(gst_turnover, 2),
            "financial_revenue": round(fin_rev, 2),
            "variance_pct": round(variance, 2),
            "direction": direction,
            "circular_trading_risk": "HIGH" if variance > 15 else "MODERATE" if variance > 5 else "LOW",
        }
