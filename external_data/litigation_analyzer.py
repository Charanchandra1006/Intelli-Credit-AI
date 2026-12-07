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

        web_cases = int(intel.get("litigation_cases") or 0)
        sector_risk = str(intel.get("sector_risk") or "low").lower()

        pdf_litigation_mentions = 0
        for ch in chunks:
            txt = str(ch.get("chunk_text", "")).lower()
            if re.search(r'\b(litigation|lawsuit|tribunal|nclt|arbitration|penalty|show cause)\b', txt):
                pdf_litigation_mentions += 1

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
