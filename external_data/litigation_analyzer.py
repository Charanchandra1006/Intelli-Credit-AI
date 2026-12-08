"""Litigation intelligence derived from Tavily/DeBERTa external intelligence and PDF RAG chunks."""
import re
from typing import Dict, Any, List, Optional


class LitigationAnalyzer:
    def analyze(
        self,
        company_name: str,
        directors: Optional[List] = None,
        external_intelligence: Optional[Dict[str, Any]] = None,
        retrieved_chunks: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        intel = external_intelligence or {}
        chunks = retrieved_chunks or []

        web_available = bool(intel.get("research_available", False))
        web_cases = int(intel.get("litigation_cases") or 0) if web_available else 0
        sector_risk = str(intel.get("sector_risk") or "unknown").lower() if web_available else "unknown"

        pdf_litigation_mentions = 0
        for ch in chunks:
            txt = str(ch.get("chunk_text", "")).lower()
            if re.search(r'\b(litigation|lawsuit|tribunal|nclt|arbitration|penalty|show cause)\b', txt):
                pdf_litigation_mentions += 1

        if not web_available and not chunks:
            return {
                "available": False,
                "litigation_cases": 0,
                "pdf_disclosures": 0,
                "litigation_risk": "UNAVAILABLE",
            }

        total_mentions = web_cases + pdf_litigation_mentions
        if web_cases >= 3 or sector_risk == "high":
            risk = "HIGH"
        elif total_mentions > 0 or sector_risk == "moderate":
            risk = "MODERATE"
        else:
            risk = "LOW"

        return {
            "available": True,
            "litigation_cases": web_cases,
            "pdf_disclosures": pdf_litigation_mentions,
            "litigation_risk": risk,
        }
