"""MCA Analyzer — requires MCA registry API feed; returns unavailable state when unconfigured."""
from typing import Dict, Any


class MCAAnalyzer:
    def analyze(self, company_name: str) -> Dict[str, Any]:
        return {
            "available": False,
            "status": "not_provided",
            "director_changes_12m": None,
            "registered_charges": None,
            "default_filings": None,
        }
