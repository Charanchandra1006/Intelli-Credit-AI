"""Due Diligence Field Insights Processor — evaluates officer site-visit and interview notes."""
from typing import Dict, Any


NEGATIVE_KEYWORDS = (
    "idle", "shutdown", "shut down", "low capacity", "strike",
    "default", "dispute", "sealed", "seized", "overdue", "underutilized",
)
POSITIVE_KEYWORDS = (
    "full capacity", "high capacity", "expanding", "expansion",
    "strong order book", "modern machinery", "well maintained",
)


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
        if any(k in lo for k in NEGATIVE_KEYWORDS):
            adj = 8
        elif any(k in lo for k in POSITIVE_KEYWORDS):
            adj = -4
        return {
            "available": True,
            "status": "analyzed",
            "insight_risk_adjustment": adj,
            "reason": cleaned,
        }
