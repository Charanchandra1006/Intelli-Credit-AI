"""Due Diligence Field Insights Processor — only evaluates supplied officer notes."""
from typing import Dict, Any


class InsightsProcessor:
    def process(self, notes: str) -> Dict[str, Any]:
        cleaned = (notes or "").strip()
        if not cleaned:
            return {
                "available": False,
                "status": "not_provided",
                "insight_risk_adjustment": 0,
                "reason": None,
            }
        lo = cleaned.lower()
        adj = 0
        if any(k in lo for k in ("idle", "shutdown", "low capacity", "strike", "default", "dispute")):
            adj = 8
        return {
            "available": True,
            "status": "analyzed",
            "insight_risk_adjustment": adj,
            "reason": cleaned,
        }
